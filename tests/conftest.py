"""
tests/conftest.py
-----------------
Shared pytest fixtures for the SEO agent test suite.
"""

from __future__ import annotations

import os

# Set a dummy API key before any module imports Settings,
# so get_settings() never fails during test collection.
os.environ.setdefault("ANTHROPIC_API_KEY", "test-key-for-pytest")


import pytest

from models.analysis import (
    ContentGap,
    ContentGapAnalysis,
    MissingEntity,
    Priority,
    SEOFactorScore,
    SEOImpact,
    SEOScore,
)
from models.page import ExtractedContent, HeadingNode, ImageData, InternalLink, PageMetadata


@pytest.fixture
def our_content() -> ExtractedContent:
    """Minimal realistic ExtractedContent for our page."""
    return ExtractedContent(
        url="https://oursite.com/area-guides/dubai-marina",
        metadata=PageMetadata(
            title="Dubai Marina Area Guide | OurSite",
            meta_description="Everything you need to know about Dubai Marina.",
            canonical_url="https://oursite.com/area-guides/dubai-marina",
        ),
        headings=[
            HeadingNode(level=1, text="Dubai Marina Area Guide", position=0),
            HeadingNode(level=2, text="Overview", position=1),
            HeadingNode(level=2, text="Properties", position=2),
        ],
        images=[
            ImageData(src="/images/dubai-marina.jpg", alt="Dubai Marina skyline"),
            ImageData(src="/images/marina-walk.jpg", alt=None),
        ],
        internal_links=[
            InternalLink(href="/properties/dubai-marina", anchor_text="Properties in Dubai Marina"),
        ],
        main_content_text="Dubai Marina is a stunning waterfront community. " * 50,
        word_count=450,
        paragraph_count=5,
        list_count=2,
        table_count=0,
        h1_count=1,
        heading_depth=2,
    )


@pytest.fixture
def competitor_content() -> ExtractedContent:
    """Richer competitor ExtractedContent for comparison."""
    return ExtractedContent(
        url="https://www.bayut.com/area-guides/dubai-marina/",
        metadata=PageMetadata(
            title="Dubai Marina Area Guide: Living, Properties & Community | Bayut",
            meta_description=(
                "Complete guide to Dubai Marina: transport, schools, "
                "restaurants, properties and more."
            ),
        ),
        headings=[
            HeadingNode(level=1, text="Dubai Marina Complete Area Guide", position=0),
            HeadingNode(level=2, text="Overview", position=1),
            HeadingNode(level=2, text="Transport & Getting Around", position=2),
            HeadingNode(level=2, text="Schools & Education", position=3),
            HeadingNode(level=2, text="Restaurants & Dining", position=4),
            HeadingNode(level=2, text="FAQs", position=5),
        ],
        images=[ImageData(src=f"/img/{i}.jpg", alt=f"Image {i}") for i in range(12)],
        internal_links=[
            InternalLink(href=f"/properties/{i}", anchor_text=f"Link {i}")
            for i in range(15)
        ],
        main_content_text="Dubai Marina is a world-class waterfront community. " * 200,
        word_count=2200,
        paragraph_count=20,
        list_count=8,
        table_count=2,
        h1_count=1,
        heading_depth=3,
    )


@pytest.fixture
def sample_gap_analysis(our_content, competitor_content) -> ContentGapAnalysis:
    return ContentGapAnalysis(
        our_url=our_content.url,
        competitor_url=competitor_content.url,
        our_strengths=["Good metadata title", "Single H1"],
        competitor_strengths=["Transport section", "Schools section", "FAQ schema"],
        our_weaknesses=["No transport info", "Low word count", "No FAQ schema"],
        content_gaps=[
            ContentGap(
                category="Transport",
                description="No metro or bus information",
                competitor_has="Full Red Line metro section with station list",
                we_have="Nothing",
                priority=Priority.HIGH,
                seo_impact=SEOImpact.HIGH,
            )
        ],
        missing_entities=[
            MissingEntity(entity="Dubai Marina Mall", entity_type="landmark"),
            MissingEntity(entity="Tram Station", entity_type="transport"),
        ],
        missing_faq_questions=["How to get to Dubai Marina?", "Best restaurants in Dubai Marina?"],
        search_intent_coverage="Competitor covers 80% of search intent; we cover ~40%.",
        eeat_assessment="Our page lacks authority signals; no author, no date, no sources.",
        executive_summary="Our Dubai Marina page scores 61/100 vs competitor's 84/100.",
    )


@pytest.fixture
def sample_seo_score(our_content, competitor_content) -> SEOScore:
    return SEOScore(
        our_url=our_content.url,
        competitor_url=competitor_content.url,
        factor_scores=[
            SEOFactorScore(
                factor="Content Depth & Topical Completeness",
                our_score=5.0,
                competitor_score=9.0,
                weight=0.25,
            ),
        ],
        our_total=61.0,
        competitor_total=84.0,
        score_delta=-23.0,
    )
