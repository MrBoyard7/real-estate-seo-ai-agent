"""
reporters/markdown_reporter.py
-------------------------------
Generates a professional Markdown SEO analysis report
from a completed SEOReport model.
"""

from __future__ import annotations

from pathlib import Path

import structlog

from config.settings import Settings
from models.analysis import Priority
from models.report import SEOReport

logger = structlog.get_logger(__name__)

PRIORITY_EMOJI = {
    Priority.HIGH: "🔴",
    Priority.MEDIUM: "🟡",
    Priority.LOW: "🟢",
}


class MarkdownReporter:
    """Writes a fully-formatted Markdown report to disk."""

    def __init__(self, settings: Settings) -> None:
        self.output_dir = Path(settings.output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def write(self, report: SEOReport) -> Path:
        """Generate and write the report. Returns the output file path."""
        content = self._render(report)
        filename = f"{report.area_name.lower().replace(' ', '-')}-seo-report-{report.report_id}.md"
        path = self.output_dir / filename
        path.write_text(content, encoding="utf-8")
        logger.info("markdown_reporter.written", path=str(path))
        return path

    def _render(self, r: SEOReport) -> str:
        sections = [
            self._header(r),
            self._executive_summary(r),
            self._seo_scores(r),
            self._content_gaps(r),
            self._missing_entities(r),
            self._missing_faqs(r),
            self._recommendations(r),
            self._suggested_outline(r),
            self._competitor_strengths(r),
            self._footer(r),
        ]
        return "\n\n".join(s for s in sections if s)

    # ── Section renderers ─────────────────────────────────────────────────────

    def _header(self, r: SEOReport) -> str:
        return f"""# SEO Analysis Report — {r.area_name}

| | |
|---|---|
| **Report ID** | `{r.report_id}` |
| **Generated** | {r.generated_at.strftime("%d %B %Y, %H:%M UTC")} |
| **Our Page** | [{r.our_content.url}]({r.our_content.url}) |
| **Competitor** | [{r.competitor_content.url}]({r.competitor_content.url}) |
| **Our Score** | **{r.seo_score.our_total:.0f}/100** |
| **Competitor Score** | **{r.seo_score.competitor_total:.0f}/100** |
| **Score Gap** | **{abs(r.score_gap):.0f} points {"behind" if r.score_gap > 0 else "ahead"}** |"""

    def _executive_summary(self, r: SEOReport) -> str:
        return f"""## 📋 Executive Summary

{r.gap_analysis.executive_summary}

**Search Intent Coverage:** {r.gap_analysis.search_intent_coverage}

**E-E-A-T Assessment:** {r.gap_analysis.eeat_assessment}"""

    def _seo_scores(self, r: SEOReport) -> str:
        rows = "\n".join(
            f"| {f.factor} | {f.our_score:.0f}/10 | {f.competitor_score:.0f}/10 | "
            f"{f.weight * 100:.0f}% | {f.notes} |"
            for f in r.seo_score.factor_scores
        )
        return f"""## 📊 SEO Score Breakdown

| Factor | Our Score | Competitor | Weight | Notes |
|--------|-----------|------------|--------|-------|
{rows}
| **TOTAL** | **{r.seo_score.our_total:.0f}/100** | **{r.seo_score.competitor_total:.0f}/100** | 100% | |"""  # noqa: E501

    def _content_gaps(self, r: SEOReport) -> str:
        if not r.gap_analysis.content_gaps:
            return ""

        rows = "\n".join(
            f"| {PRIORITY_EMOJI[g.priority]} {g.priority.value.capitalize()} "
            f"| {g.category} | {g.description} | {g.competitor_has} |"
            for g in r.gap_analysis.content_gaps
        )
        return f"""## 🕳️ Content Gaps

| Priority | Category | Gap | Competitor Has |
|----------|----------|-----|----------------|
{rows}"""

    def _missing_entities(self, r: SEOReport) -> str:
        if not r.gap_analysis.missing_entities:
            return ""

        by_type: dict[str, list[str]] = {}
        for e in r.gap_analysis.missing_entities:
            by_type.setdefault(e.entity_type, []).append(e.entity)

        lines = ["## 🏷️ Missing Entities\n"]
        for entity_type, entities in sorted(by_type.items()):
            lines.append(f"**{entity_type.title()}s:** {', '.join(entities)}")
        return "\n".join(lines)

    def _missing_faqs(self, r: SEOReport) -> str:
        if not r.gap_analysis.missing_faq_questions:
            return ""

        questions = "\n".join(f"- {q}" for q in r.gap_analysis.missing_faq_questions)
        return f"""## ❓ Missing FAQ Content

The following questions are answered by competitors but not by our page:

{questions}"""

    def _recommendations(self, r: SEOReport) -> str:
        if not r.recommendations:
            return ""

        lines = ["## ✅ Prioritized Recommendations\n"]

        for i, rec in enumerate(r.recommendations, 1):
            emoji = PRIORITY_EMOJI[rec.priority]
            lines.append(f"### {i}. {rec.title} {emoji}")
            lines.append(f"**Priority:** {rec.priority.value.upper()} | "
                         f"**SEO Impact:** {rec.seo_impact.value.upper()} | "
                         f"**Effort:** {rec.implementation_effort.capitalize()} | "
                         f"**Est. Score Gain:** +{rec.estimated_score_gain:.0f} pts")
            lines.append(f"\n{rec.description}")
            if rec.content_brief:
                lines.append(f"\n> **Content Brief:** {rec.content_brief}")
            lines.append("")

        return "\n".join(lines)

    def _suggested_outline(self, r: SEOReport) -> str:
        if not r.suggested_outline:
            return ""

        lines = ["## 📐 Suggested Content Outline\n"]
        for section in r.suggested_outline:
            prefix = "#" * (section.level + 1)
            lines.append(f"{prefix} {section.heading}")
            lines.append(f"*{section.purpose}*")
            if section.key_points:
                lines.extend(f"- {p}" for p in section.key_points)
            if section.entities_to_mention:
                lines.append(f"**Entities to mention:** {', '.join(section.entities_to_mention)}")
            if section.estimated_word_count:
                lines.append(f"**Target word count:** ~{section.estimated_word_count}")
            lines.append("")

        return "\n".join(lines)

    def _competitor_strengths(self, r: SEOReport) -> str:
        strengths = "\n".join(f"- {s}" for s in r.gap_analysis.competitor_strengths)
        weaknesses = "\n".join(f"- {w}" for w in r.gap_analysis.our_weaknesses)
        our_strengths = "\n".join(f"- {s}" for s in r.gap_analysis.our_strengths)
        return f"""## 🔍 Competitive Analysis

### Competitor Strengths

{strengths}

### Our Weaknesses

{weaknesses}

### Our Strengths

{our_strengths}"""

    def _footer(self, r: SEOReport) -> str:
        high = len(r.high_priority_recommendations)
        total_gain = r.total_estimated_score_gain
        return f"""---

*Generated by Real Estate SEO AI Agent v{r.agent_version} · "
f"Report ID: {r.report_id} · {high} high-priority actions identified · "
f"Estimated total score gain if all recommendations implemented: +{total_gain:.0f} pts*"""
