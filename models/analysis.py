"""
models/analysis.py
------------------
Pydantic v2 models for content gap analysis,
SEO scoring, and actionable recommendations.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class Priority(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SEOImpact(StrEnum):
    HIGH = "high"      # Estimated +5–10 score points
    MEDIUM = "medium"  # Estimated +2–4 score points
    LOW = "low"        # Estimated +0–2 score points


class ContentGap(BaseModel):
    """A single identified content gap between our page and a competitor's."""

    category: str = Field(
        ...,
        description="e.g. 'Transport', 'Schools', 'FAQ', 'Internal Links', 'Schema'"
    )
    description: str = Field(..., description="Clear description of what is missing")
    competitor_has: str = Field(..., description="What the competitor has that we don't")
    we_have: str = Field(..., description="What we currently have (if anything)")
    priority: Priority
    seo_impact: SEOImpact


class MissingEntity(BaseModel):
    """A named entity (landmark, school, transport, etc.) missing from our page."""

    entity: str = Field(..., description="e.g. 'The Marina Mall', 'Tram Station'")
    entity_type: str = Field(..., description="e.g. 'landmark', 'school', 'transport'")
    found_on_competitor: bool = True


class ContentGapAnalysis(BaseModel):
    """
    Full LLM-generated content gap analysis between
    our area guide page and a competitor's.
    """

    our_url: str
    competitor_url: str

    # Strengths and weaknesses
    our_strengths: list[str] = Field(default_factory=list)
    competitor_strengths: list[str] = Field(default_factory=list)
    our_weaknesses: list[str] = Field(default_factory=list)

    # Gap details
    content_gaps: list[ContentGap] = Field(default_factory=list)
    missing_entities: list[MissingEntity] = Field(default_factory=list)
    missing_faq_questions: list[str] = Field(default_factory=list)

    # Search intent
    search_intent_coverage: str = Field(
        ...,
        description="Assessment of how well we cover user search intent vs competitor"
    )
    eeat_assessment: str = Field(
        ...,
        description="Assessment of E-E-A-T signals on our page vs competitor"
    )

    # Summary
    executive_summary: str


class SEOFactorScore(BaseModel):
    """Score for a single SEO factor."""

    factor: str
    our_score: float = Field(..., ge=0, le=10)
    competitor_score: float = Field(..., ge=0, le=10)
    weight: float = Field(..., ge=0, le=1, description="Weight in final score")
    notes: str = ""


class SEOScore(BaseModel):
    """
    Weighted SEO score for both pages across all factors.
    """

    our_url: str
    competitor_url: str

    factor_scores: list[SEOFactorScore] = Field(default_factory=list)

    our_total: float = Field(..., ge=0, le=100)
    competitor_total: float = Field(..., ge=0, le=100)
    score_delta: float = Field(..., description="Positive = we're ahead, negative = behind")


class Recommendation(BaseModel):
    """A single actionable SEO recommendation."""

    id: str = Field(..., description="e.g. 'REC-001'")
    title: str
    description: str
    section_affected: str = Field(..., description="Which section or element to change")
    action_type: Literal[
        "add_section",
        "rewrite_section",
        "add_faq",
        "add_schema",
        "add_internal_links",
        "improve_metadata",
        "add_images",
        "add_entity_mentions",
        "improve_readability",
    ]
    priority: Priority
    seo_impact: SEOImpact
    estimated_score_gain: float = Field(..., ge=0, le=10)
    implementation_effort: Literal["low", "medium", "high"]
    content_brief: str | None = Field(
        None,
        description="Brief for the content team on what to write"
    )


class ContentOutlineSection(BaseModel):
    """A section in the recommended content outline."""

    heading: str
    level: int = Field(..., ge=1, le=3)
    purpose: str
    key_points: list[str] = Field(default_factory=list)
    entities_to_mention: list[str] = Field(default_factory=list)
    estimated_word_count: int = 0
