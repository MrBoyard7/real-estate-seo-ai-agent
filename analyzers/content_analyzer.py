"""
analyzers/content_analyzer.py
------------------------------
LLM-powered content gap analysis and recommendation generation.
Uses Claude 3.5 Sonnet via the Anthropic SDK with structured JSON output.
"""

from __future__ import annotations

import json
from pathlib import Path

import anthropic
import structlog

from config.settings import Settings
from models.analysis import ContentGapAnalysis, Recommendation
from models.page import ExtractedContent

logger = structlog.get_logger(__name__)

PROMPTS_DIR = Path(__file__).parent.parent / "prompts"


class ContentAnalyzer:
    """
    Uses Claude 3.5 Sonnet to analyze content gaps between
    our area guide pages and competitors, then generates
    prioritized, actionable recommendations.
    """

    def __init__(self, settings: Settings) -> None:
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.model = settings.llm_model
        self.max_tokens = settings.llm_max_tokens

    async def analyze_gap(
        self,
        our_content: ExtractedContent,
        competitor_content: ExtractedContent,
    ) -> ContentGapAnalysis:
        """
        Perform LLM content gap analysis.

        Returns a fully validated ContentGapAnalysis Pydantic model.
        """
        logger.info(
            "content_analyzer.analyze_gap.start",
            our_url=our_content.url,
            competitor_url=competitor_content.url,
        )

        prompt = self._build_gap_prompt(our_content, competitor_content)

        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=self._gap_analysis_system_prompt(),
            messages=[{"role": "user", "content": prompt}],
        )

        raw_text = response.content[0].text
        clean_json = self._strip_markdown_fences(raw_text)

        try:
            data = json.loads(clean_json)
            analysis = ContentGapAnalysis(
                our_url=our_content.url,
                competitor_url=competitor_content.url,
                **data,
            )
        except (json.JSONDecodeError, ValueError) as exc:
            logger.error("content_analyzer.parse_error", error=str(exc), raw=raw_text[:500])
            raise ValueError(f"Failed to parse LLM gap analysis response: {exc}") from exc

        logger.info(
            "content_analyzer.analyze_gap.complete",
            gaps=len(analysis.content_gaps),
            missing_entities=len(analysis.missing_entities),
        )
        return analysis

    async def generate_recommendations(
        self,
        our_content: ExtractedContent,
        gap_analysis: ContentGapAnalysis,
        seo_score,
    ) -> list[Recommendation]:
        """
        Generate prioritized, actionable recommendations based on gap analysis.
        """
        logger.info("content_analyzer.generate_recommendations.start")

        prompt = self._build_recommendations_prompt(our_content, gap_analysis, seo_score)

        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=self._recommendations_system_prompt(),
            messages=[{"role": "user", "content": prompt}],
        )

        raw_text = response.content[0].text
        clean_json = self._strip_markdown_fences(raw_text)

        try:
            data = json.loads(clean_json)
            recommendations = [Recommendation(**r) for r in data.get("recommendations", [])]
        except (json.JSONDecodeError, ValueError) as exc:
            logger.error("content_analyzer.recommendations_parse_error", error=str(exc))
            raise ValueError(f"Failed to parse recommendations: {exc}") from exc

        # Sort by estimated score gain descending
        recommendations.sort(key=lambda r: r.estimated_score_gain, reverse=True)

        logger.info(
            "content_analyzer.generate_recommendations.complete",
            count=len(recommendations),
        )
        return recommendations

    # ── Prompt builders ───────────────────────────────────────────────────────

    def _build_gap_prompt(
        self,
        our: ExtractedContent,
        competitor: ExtractedContent,
    ) -> str:
        return f"""
You are analyzing two area guide pages for a UAE real estate classifieds website.

== OUR PAGE ==
URL: {our.url}
Title: {our.metadata.title}
Meta Description: {our.metadata.meta_description}
Word Count: {our.word_count}
Headings: {[f"H{h.level}: {h.text}" for h in our.headings]}
FAQs: {len(our.faqs)} found
Schema Types: {[s.schema_type for s in our.schema_items]}
Internal Links: {len(our.internal_links)} found
Images: {len(our.images)} (alt coverage: {our.image_alt_coverage:.0%})

Content Sample (first 3000 chars):
{our.main_content_text[:3000]}

== COMPETITOR PAGE ==
URL: {competitor.url}
Title: {competitor.metadata.title}
Meta Description: {competitor.metadata.meta_description}
Word Count: {competitor.word_count}
Headings: {[f"H{h.level}: {h.text}" for h in competitor.headings]}
FAQs: {len(competitor.faqs)} found
Schema Types: {[s.schema_type for s in competitor.schema_items]}
Internal Links: {len(competitor.internal_links)} found
Images: {len(competitor.images)} (alt coverage: {competitor.image_alt_coverage:.0%})

Content Sample (first 3000 chars):
{competitor.main_content_text[:3000]}

== TASK ==
Perform a thorough content gap analysis. Identify every meaningful way the competitor
outperforms our page for SEO. Be specific and concrete — name actual sections, entities,
facts, and topics.

Return ONLY valid JSON matching this schema (no markdown, no prose):
{{
  "our_strengths": ["..."],
  "competitor_strengths": ["..."],
  "our_weaknesses": ["..."],
  "content_gaps": [
    {{
      "category": "Transport",
      "description": "We have no metro or bus information",
      "competitor_has": "Full metro station list with Red Line coverage details",
      "we_have": "One sentence mention of Dubai Metro",
      "priority": "high",
      "seo_impact": "high"
    }}
  ],
  "missing_entities": [
    {{
      "entity": "Dubai Marina Mall",
      "entity_type": "landmark",
      "found_on_competitor": true
    }}
  ],
  "missing_faq_questions": ["How to get to Dubai Marina?", "..."],
  "search_intent_coverage": "...",
  "eeat_assessment": "...",
  "executive_summary": "..."
}}
"""

    def _build_recommendations_prompt(
        self,
        our: ExtractedContent,
        gap_analysis: ContentGapAnalysis,
        seo_score,
    ) -> str:
        gaps_text = "\n".join(
            f"- [{g.priority.value.upper()}] {g.category}: {g.description}"
            for g in gap_analysis.content_gaps
        )
        return f"""
Based on this SEO gap analysis for {our.url}, generate a prioritized list of
actionable recommendations.

CONTENT GAPS IDENTIFIED:
{gaps_text}

MISSING ENTITIES:
{", ".join(e.entity for e in gap_analysis.missing_entities[:20])}

OUR SEO SCORE: {seo_score.our_total:.0f}/100
COMPETITOR SEO SCORE: {seo_score.competitor_total:.0f}/100

EXECUTIVE SUMMARY:
{gap_analysis.executive_summary}

Return ONLY valid JSON:
{{
  "recommendations": [
    {{
      "id": "REC-001",
      "title": "Add Metro & Transport Section",
      "description": "Create a dedicated H2 section covering Dubai Metro Red Line...",
      "section_affected": "Main content area",
      "action_type": "add_section",
      "priority": "high",
      "seo_impact": "high",
      "estimated_score_gain": 8.0,
      "implementation_effort": "medium",
      "content_brief": "Write 300-400 words covering: Red Line stations within 500m, bus routes 8/84/X28, tram connections at Jumeirah Beach Residence. Include a table of stations with walking times."  # noqa: E501
    }}
  ]
}}
"""

    @staticmethod
    def _gap_analysis_system_prompt() -> str:
        return (
            "You are a senior technical SEO specialist with 10+ years of experience "
            "in the UAE real estate market. You specialize in topical authority, semantic SEO, "
            "and content gap analysis. You always return valid, parseable JSON with no preamble."
        )

    @staticmethod
    def _recommendations_system_prompt() -> str:
        return (
            "You are a senior SEO content strategist. You generate specific, actionable "
            "recommendations with concrete content briefs that a writer can immediately act on. "
            "You always return valid, parseable JSON with no preamble."
        )

    @staticmethod
    def _strip_markdown_fences(text: str) -> str:
        """Remove ```json ... ``` wrappers if the model adds them."""
        text = text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[-1]
        if text.endswith("```"):
            text = text.rsplit("```", 1)[0]
        return text.strip()
