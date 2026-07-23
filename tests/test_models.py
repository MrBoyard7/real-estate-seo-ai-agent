"""
tests/test_models.py
--------------------
Unit tests for all Pydantic models.
Validates field logic, computed properties, and edge cases.
"""

from __future__ import annotations

import pytest

from models.analysis import (
    Priority,
    Recommendation,
    SEOImpact,
)
from models.page import (
    ExtractedContent,
    HeadingNode,
    ImageData,
    PageMetadata,
    SchemaItem,
)
from models.report import SEOReport

# ── PageMetadata ──────────────────────────────────────────────────────────────

class TestPageMetadata:

    def test_all_fields_optional(self):
        meta = PageMetadata()
        assert meta.title is None
        assert meta.meta_description is None

    def test_fields_set_correctly(self):
        meta = PageMetadata(title="Test", meta_description="Desc")
        assert meta.title == "Test"
        assert meta.meta_description == "Desc"


# ── HeadingNode ───────────────────────────────────────────────────────────────

class TestHeadingNode:

    def test_valid_heading(self):
        h = HeadingNode(level=1, text="Dubai Marina", position=0)
        assert h.level == 1

    def test_level_must_be_1_to_6(self):
        with pytest.raises(Exception):
            HeadingNode(level=0, text="Bad", position=0)
        with pytest.raises(Exception):
            HeadingNode(level=7, text="Bad", position=0)

    def test_text_required(self):
        with pytest.raises(Exception):
            HeadingNode(level=1, text="", position=0)


# ── ImageData ─────────────────────────────────────────────────────────────────

class TestImageData:

    def test_image_with_alt(self):
        img = ImageData(src="/img.jpg", alt="Dubai skyline")
        assert img.alt == "Dubai skyline"

    def test_image_without_alt(self):
        img = ImageData(src="/img.jpg")
        assert img.alt is None

    def test_decorative_default_false(self):
        img = ImageData(src="/img.jpg")
        assert img.is_decorative is False


# ── ExtractedContent ──────────────────────────────────────────────────────────

class TestExtractedContent:

    def test_has_faq_schema_true(self):
        content = ExtractedContent(
            url="https://example.com",
            schema_items=[SchemaItem(schema_type="FAQPage", raw={})],
        )
        assert content.has_faq_schema is True

    def test_has_faq_schema_false(self):
        content = ExtractedContent(
            url="https://example.com",
            schema_items=[SchemaItem(schema_type="BreadcrumbList", raw={})],
        )
        assert content.has_faq_schema is False

    def test_has_faq_schema_empty(self):
        content = ExtractedContent(url="https://example.com")
        assert content.has_faq_schema is False

    def test_image_alt_coverage_all(self):
        content = ExtractedContent(
            url="https://example.com",
            images=[
                ImageData(src="/a.jpg", alt="A"),
                ImageData(src="/b.jpg", alt="B"),
            ],
        )
        assert content.image_alt_coverage == 1.0

    def test_image_alt_coverage_none(self):
        content = ExtractedContent(
            url="https://example.com",
            images=[
                ImageData(src="/a.jpg", alt=None),
                ImageData(src="/b.jpg", alt=""),
            ],
        )
        assert content.image_alt_coverage == 0.0

    def test_image_alt_coverage_no_images(self):
        content = ExtractedContent(url="https://example.com", images=[])
        assert content.image_alt_coverage == 0.0

    def test_image_alt_coverage_partial(self):
        content = ExtractedContent(
            url="https://example.com",
            images=[
                ImageData(src="/a.jpg", alt="A"),
                ImageData(src="/b.jpg", alt=None),
            ],
        )
        assert content.image_alt_coverage == 0.5

    def test_heading_structure_valid_with_h1_first(self):
        content = ExtractedContent(
            url="https://example.com",
            headings=[
                HeadingNode(level=1, text="Title", position=0),
                HeadingNode(level=2, text="Sub", position=1),
            ],
        )
        assert content.heading_structure_valid is True

    def test_heading_structure_invalid_no_h1_first(self):
        content = ExtractedContent(
            url="https://example.com",
            headings=[
                HeadingNode(level=2, text="Sub", position=0),
                HeadingNode(level=1, text="Title", position=1),
            ],
        )
        assert content.heading_structure_valid is False

    def test_heading_structure_invalid_empty(self):
        content = ExtractedContent(url="https://example.com", headings=[])
        assert content.heading_structure_valid is False

    def test_default_empty_lists(self):
        content = ExtractedContent(url="https://example.com")
        assert content.headings == []
        assert content.images == []
        assert content.internal_links == []
        assert content.faqs == []
        assert content.schema_items == []


# ── SEOScore ──────────────────────────────────────────────────────────────────

class TestSEOScore:

    def test_score_delta_negative_when_behind(self, sample_seo_score):
        assert sample_seo_score.score_delta < 0

    def test_score_delta_value(self, sample_seo_score):
        assert sample_seo_score.score_delta == pytest.approx(-23.0)


# ── SEOReport ─────────────────────────────────────────────────────────────────

class TestSEOReport:

    @pytest.fixture
    def report(self, our_content, competitor_content, sample_gap_analysis, sample_seo_score):
        return SEOReport(
            report_id="R001",
            area_name="Test Area",
            our_content=our_content,
            competitor_content=competitor_content,
            gap_analysis=sample_gap_analysis,
            seo_score=sample_seo_score,
            recommendations=[
                Recommendation(
                    id="REC-001",
                    title="Fix A",
                    description="Do A",
                    section_affected="Main",
                    action_type="add_section",
                    priority=Priority.HIGH,
                    seo_impact=SEOImpact.HIGH,
                    estimated_score_gain=5.0,
                    implementation_effort="low",
                ),
                Recommendation(
                    id="REC-002",
                    title="Fix B",
                    description="Do B",
                    section_affected="Head",
                    action_type="add_schema",
                    priority=Priority.LOW,
                    seo_impact=SEOImpact.LOW,
                    estimated_score_gain=2.0,
                    implementation_effort="low",
                ),
            ],
        )

    def test_high_priority_recommendations(self, report):
        high = report.high_priority_recommendations
        assert len(high) == 1
        assert high[0].id == "REC-001"

    def test_total_estimated_score_gain(self, report):
        assert report.total_estimated_score_gain == pytest.approx(7.0)

    def test_score_gap(self, report):
        assert report.score_gap == pytest.approx(23.0)

    def test_report_id_set(self, report):
        assert report.report_id == "R001"

    def test_area_name_set(self, report):
        assert report.area_name == "Test Area"
