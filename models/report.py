"""
models/report.py
----------------
Top-level report model that aggregates all analysis outputs
into a single, serializable structure.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from models.analysis import (
    ContentGapAnalysis,
    ContentOutlineSection,
    Recommendation,
    SEOScore,
)
from models.page import ExtractedContent


class SEOReport(BaseModel):
    """
    The complete SEO analysis report for one area guide page
    vs one competitor page.
    """

    # Metadata
    report_id: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    area_name: str = Field(..., description="e.g. 'Dubai Marina'")
    agent_version: str = "1.0.0"

    # Source data
    our_content: ExtractedContent
    competitor_content: ExtractedContent

    # Analysis
    gap_analysis: ContentGapAnalysis
    seo_score: SEOScore

    # Outputs
    recommendations: list[Recommendation] = Field(default_factory=list)
    suggested_outline: list[ContentOutlineSection] = Field(default_factory=list)

    # Derived properties
    @property
    def high_priority_recommendations(self) -> list[Recommendation]:
        return [r for r in self.recommendations if r.priority.value == "high"]

    @property
    def total_estimated_score_gain(self) -> float:
        return sum(r.estimated_score_gain for r in self.recommendations)

    @property
    def score_gap(self) -> float:
        return self.seo_score.competitor_total - self.seo_score.our_total
