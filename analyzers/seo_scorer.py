"""
analyzers/seo_scorer.py
------------------------
Rule-based SEO scoring engine.
Scores both pages across 10 weighted factors using a deterministic rubric.
LLM is NOT used here — scoring is reproducible and explainable.
"""

from __future__ import annotations

import structlog

from config.settings import Settings
from models.analysis import ContentGapAnalysis, SEOFactorScore, SEOScore
from models.page import ExtractedContent

logger = structlog.get_logger(__name__)

# ── Scoring weights (must sum to 1.0) ─────────────────────────────────────────
FACTOR_WEIGHTS: dict[str, float] = {
    "Content Depth & Topical Completeness": 0.25,
    "Entity & Semantic Coverage":           0.20,
    "Internal Linking":                     0.15,
    "Heading Structure":                    0.10,
    "Keyword Coverage":                     0.10,
    "Schema Markup":                        0.08,
    "Metadata Quality":                     0.05,
    "Image Optimization":                   0.04,
    "Content Freshness Signals":            0.02,
    "Readability":                          0.01,
}


class SEOScorer:
    """
    Scores two pages across 10 SEO factors using a weighted rubric.
    Returns an SEOScore with per-factor breakdown and weighted totals.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def score(
        self,
        our_content: ExtractedContent,
        competitor_content: ExtractedContent,
        gap_analysis: ContentGapAnalysis,
    ) -> SEOScore:
        logger.info("seo_scorer.score.start")

        factor_scores: list[SEOFactorScore] = []

        scorers = [
            ("Content Depth & Topical Completeness", self._score_content_depth),
            ("Entity & Semantic Coverage",           self._score_entity_coverage),
            ("Internal Linking",                     self._score_internal_linking),
            ("Heading Structure",                    self._score_heading_structure),
            ("Keyword Coverage",                     self._score_keyword_coverage),
            ("Schema Markup",                        self._score_schema),
            ("Metadata Quality",                     self._score_metadata),
            ("Image Optimization",                   self._score_images),
            ("Content Freshness Signals",            self._score_freshness),
            ("Readability",                          self._score_readability),
        ]

        for factor_name, scorer_fn in scorers:
            our_s, comp_s, notes = scorer_fn(our_content, competitor_content, gap_analysis)
            factor_scores.append(
                SEOFactorScore(
                    factor=factor_name,
                    our_score=round(our_s, 1),
                    competitor_score=round(comp_s, 1),
                    weight=FACTOR_WEIGHTS[factor_name],
                    notes=notes,
                )
            )

        our_total = sum(f.our_score * f.weight for f in factor_scores) * 10
        comp_total = sum(f.competitor_score * f.weight for f in factor_scores) * 10

        result = SEOScore(
            our_url=our_content.url,
            competitor_url=competitor_content.url,
            factor_scores=factor_scores,
            our_total=round(our_total, 1),
            competitor_total=round(comp_total, 1),
            score_delta=round(our_total - comp_total, 1),
        )

        logger.info(
            "seo_scorer.score.complete",
            our_total=result.our_total,
            competitor_total=result.competitor_total,
        )
        return result

    # ── Factor scorers (each returns: our_score, competitor_score, notes) ─────

    def _score_content_depth(
        self,
        ours: ExtractedContent,
        comp: ExtractedContent,
        _gap: ContentGapAnalysis,
    ) -> tuple[float, float, str]:
        """Score based on word count, paragraph count, lists, and tables."""
        def depth_score(c: ExtractedContent) -> float:
            score = 0.0
            score += min(c.word_count / 300, 3.0)           # Up to 3pts for 900+ words
            score += min(c.paragraph_count / 5, 2.0)        # Up to 2pts for 10+ paras
            score += min(c.list_count / 3, 2.0)             # Up to 2pts for 6+ lists
            score += min(c.table_count / 1, 1.0)            # Up to 1pt for tables
            score += min(len(c.faqs) / 5, 2.0)              # Up to 2pts for FAQs
            return min(score, 10.0)

        our_s = depth_score(ours)
        comp_s = depth_score(comp)
        notes = (
            f"Ours: {ours.word_count} words, {ours.list_count} lists, {len(ours.faqs)} FAQs | "
            f"Competitor: {comp.word_count} words, {comp.list_count} lists, {len(comp.faqs)} FAQs"
        )
        return our_s, comp_s, notes

    def _score_entity_coverage(
        self,
        ours: ExtractedContent,
        comp: ExtractedContent,
        gap: ContentGapAnalysis,
    ) -> tuple[float, float, str]:
        """Approximate entity coverage based on missing entities found in gap analysis."""
        total_missing = len(gap.missing_entities)
        # Competitor by definition has all entities we've identified
        comp_s = 9.0
        # Penalise our score by missing entities
        our_s = max(2.0, 9.0 - min(total_missing * 0.5, 7.0))
        notes = f"{total_missing} entities present on competitor page but missing from ours"
        return our_s, comp_s, notes

    def _score_internal_linking(
        self,
        ours: ExtractedContent,
        comp: ExtractedContent,
        _gap: ContentGapAnalysis,
    ) -> tuple[float, float, str]:
        def link_score(c: ExtractedContent) -> float:
            content_links = [lnk for lnk in c.internal_links if not lnk.is_nav]
            return min(len(content_links) / 2, 10.0)

        our_s = link_score(ours)
        comp_s = link_score(comp)
        our_content_links = sum(1 for lnk in ours.internal_links if not lnk.is_nav)
        comp_content_links = sum(1 for lnk in comp.internal_links if not lnk.is_nav)
        notes = (
            f"Content internal links — Ours: {our_content_links} "
            f"| Competitor: {comp_content_links}"
        )
        return our_s, comp_s, notes

    def _score_heading_structure(
        self,
        ours: ExtractedContent,
        comp: ExtractedContent,
        _gap: ContentGapAnalysis,
    ) -> tuple[float, float, str]:
        def heading_score(c: ExtractedContent) -> float:
            score = 0.0
            if c.h1_count == 1:
                score += 3.0
            elif c.h1_count > 1:
                score += 1.0  # Multiple H1s are bad
            score += min(len(c.headings) / 3, 4.0)  # Up to 4pts for 12+ headings
            if c.heading_structure_valid:
                score += 3.0
            return min(score, 10.0)

        return (
            heading_score(ours),
            heading_score(comp),
            f"H1 count — Ours: {ours.h1_count} | Competitor: {comp.h1_count}",
        )

    def _score_keyword_coverage(
        self,
        ours: ExtractedContent,
        comp: ExtractedContent,
        _gap: ContentGapAnalysis,
    ) -> tuple[float, float, str]:
        """Simple keyword density heuristic — full implementation would use a keyword list."""
        our_s = min(ours.word_count / 150, 10.0)
        comp_s = min(comp.word_count / 150, 10.0)
        return our_s, comp_s, "Approximated from word count; integrate keyword list for precision"

    def _score_schema(
        self,
        ours: ExtractedContent,
        comp: ExtractedContent,
        _gap: ContentGapAnalysis,
    ) -> tuple[float, float, str]:
        def schema_score(c: ExtractedContent) -> float:
            score = min(len(c.schema_items) * 2.0, 6.0)
            if c.has_faq_schema:
                score += 4.0
            return min(score, 10.0)

        our_types = [s.schema_type for s in ours.schema_items]
        comp_types = [s.schema_type for s in comp.schema_items]
        notes = f"Schema types — Ours: {our_types or 'none'} | Competitor: {comp_types or 'none'}"
        return schema_score(ours), schema_score(comp), notes

    def _score_metadata(
        self,
        ours: ExtractedContent,
        comp: ExtractedContent,
        _gap: ContentGapAnalysis,
    ) -> tuple[float, float, str]:
        def meta_score(c: ExtractedContent) -> float:
            score = 0.0
            if c.metadata.title:
                score += 3.0
                if 30 <= len(c.metadata.title) <= 60:
                    score += 2.0
            if c.metadata.meta_description:
                score += 3.0
                if 120 <= len(c.metadata.meta_description) <= 160:
                    score += 2.0
            return min(score, 10.0)

        return meta_score(ours), meta_score(comp), "Based on title and meta description length"

    def _score_images(
        self,
        ours: ExtractedContent,
        comp: ExtractedContent,
        _gap: ContentGapAnalysis,
    ) -> tuple[float, float, str]:
        def img_score(c: ExtractedContent) -> float:
            if not c.images:
                return 0.0
            score = min(len(c.images) / 2, 5.0)
            score += c.image_alt_coverage * 5.0
            return min(score, 10.0)

        notes = (
            f"Alt coverage — Ours: {ours.image_alt_coverage:.0%} ({len(ours.images)} imgs) | "
            f"Competitor: {comp.image_alt_coverage:.0%} ({len(comp.images)} imgs)"
        )
        return img_score(ours), img_score(comp), notes

    def _score_freshness(
        self,
        ours: ExtractedContent,
        comp: ExtractedContent,
        _gap: ContentGapAnalysis,
    ) -> tuple[float, float, str]:
        """Placeholder — would look for date signals, 'last updated' text, etc."""
        return 5.0, 5.0, "Freshness signals require date extraction (not yet implemented)"

    def _score_readability(
        self,
        ours: ExtractedContent,
        comp: ExtractedContent,
        _gap: ContentGapAnalysis,
    ) -> tuple[float, float, str]:
        """Approximate readability from avg sentence length."""
        def readability(c: ExtractedContent) -> float:
            words = c.main_content_text.split()
            sentences = c.main_content_text.count(".") + c.main_content_text.count("?")
            if not sentences:
                return 5.0
            avg = len(words) / sentences
            # Ideal: 15-20 words/sentence
            if 15 <= avg <= 20:
                return 9.0
            elif 10 <= avg <= 25:
                return 7.0
            return 5.0

        return readability(ours), readability(comp), "Based on avg sentence length"
