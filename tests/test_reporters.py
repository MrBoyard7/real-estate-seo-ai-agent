"""
tests/test_reporters.py
-----------------------
Unit tests for MarkdownReporter and JSONReporter.
No network calls — uses in-memory fixtures only.
"""

from __future__ import annotations

import json
from datetime import datetime

import pytest

from models.analysis import (
    ContentOutlineSection,
    Priority,
    Recommendation,
    SEOImpact,
)
from models.report import SEOReport
from reporters.json_reporter import JSONReporter
from reporters.markdown_reporter import MarkdownReporter


@pytest.fixture
def full_report(our_content, competitor_content, sample_gap_analysis, sample_seo_score):
    return SEOReport(
        report_id="TEST01",
        generated_at=datetime(2026, 1, 15, 10, 0, 0),
        area_name="Dubai Marina",
        agent_version="1.0.0",
        our_content=our_content,
        competitor_content=competitor_content,
        gap_analysis=sample_gap_analysis,
        seo_score=sample_seo_score,
        recommendations=[
            Recommendation(
                id="REC-001",
                title="Add Transport Section",
                description="Add a metro and bus section.",
                section_affected="Main content",
                action_type="add_section",
                priority=Priority.HIGH,
                seo_impact=SEOImpact.HIGH,
                estimated_score_gain=8.0,
                implementation_effort="medium",
                content_brief="Write 300 words about metro stations.",
            ),
            Recommendation(
                id="REC-002",
                title="Add FAQ Schema",
                description="Implement FAQPage JSON-LD.",
                section_affected="Head section",
                action_type="add_schema",
                priority=Priority.MEDIUM,
                seo_impact=SEOImpact.MEDIUM,
                estimated_score_gain=4.0,
                implementation_effort="low",
            ),
        ],
        suggested_outline=[
            ContentOutlineSection(
                heading="Getting Around Dubai Marina",
                level=2,
                purpose="Cover transport options",
                key_points=["Metro Red Line", "Dubai Tram"],
                entities_to_mention=["DMCC Station"],
                estimated_word_count=350,
            )
        ],
    )


# ── MarkdownReporter ──────────────────────────────────────────────────────────

class TestMarkdownReporter:

    def test_write_creates_file(self, tmp_path, full_report):
        from config.settings import Settings
        settings = Settings(anthropic_api_key="test", output_dir=str(tmp_path))
        reporter = MarkdownReporter(settings)
        path = reporter.write(full_report)
        assert path.exists()

    def test_output_contains_area_name(self, tmp_path, full_report):
        from config.settings import Settings
        settings = Settings(anthropic_api_key="test", output_dir=str(tmp_path))
        reporter = MarkdownReporter(settings)
        path = reporter.write(full_report)
        content = path.read_text(encoding="utf-8")
        assert "Dubai Marina" in content

    def test_output_contains_report_id(self, tmp_path, full_report):
        from config.settings import Settings
        settings = Settings(anthropic_api_key="test", output_dir=str(tmp_path))
        reporter = MarkdownReporter(settings)
        path = reporter.write(full_report)
        content = path.read_text(encoding="utf-8")
        assert "TEST01" in content

    def test_output_contains_recommendations(self, tmp_path, full_report):
        from config.settings import Settings
        settings = Settings(anthropic_api_key="test", output_dir=str(tmp_path))
        reporter = MarkdownReporter(settings)
        path = reporter.write(full_report)
        content = path.read_text(encoding="utf-8")
        assert "Add Transport Section" in content
        assert "Add FAQ Schema" in content

    def test_output_contains_seo_scores(self, tmp_path, full_report):
        from config.settings import Settings
        settings = Settings(anthropic_api_key="test", output_dir=str(tmp_path))
        reporter = MarkdownReporter(settings)
        path = reporter.write(full_report)
        content = path.read_text(encoding="utf-8")
        assert "61" in content
        assert "84" in content

    def test_output_contains_content_gaps(self, tmp_path, full_report):
        from config.settings import Settings
        settings = Settings(anthropic_api_key="test", output_dir=str(tmp_path))
        reporter = MarkdownReporter(settings)
        path = reporter.write(full_report)
        content = path.read_text(encoding="utf-8")
        assert "Transport" in content

    def test_output_contains_outline(self, tmp_path, full_report):
        from config.settings import Settings
        settings = Settings(anthropic_api_key="test", output_dir=str(tmp_path))
        reporter = MarkdownReporter(settings)
        path = reporter.write(full_report)
        content = path.read_text(encoding="utf-8")
        assert "Getting Around Dubai Marina" in content

    def test_filename_uses_area_name(self, tmp_path, full_report):
        from config.settings import Settings
        settings = Settings(anthropic_api_key="test", output_dir=str(tmp_path))
        reporter = MarkdownReporter(settings)
        path = reporter.write(full_report)
        assert "dubai-marina" in path.name

    def test_output_dir_created_if_missing(self, tmp_path, full_report):
        from config.settings import Settings
        new_dir = tmp_path / "nested" / "reports"
        settings = Settings(anthropic_api_key="test", output_dir=str(new_dir))
        reporter = MarkdownReporter(settings)
        reporter.write(full_report)
        assert new_dir.exists()


# ── JSONReporter ──────────────────────────────────────────────────────────────

class TestJSONReporter:

    def test_write_creates_file(self, tmp_path, full_report):
        from config.settings import Settings
        settings = Settings(anthropic_api_key="test", output_dir=str(tmp_path))
        reporter = JSONReporter(settings)
        path = reporter.write(full_report)
        assert path.exists()

    def test_output_is_valid_json(self, tmp_path, full_report):
        from config.settings import Settings
        settings = Settings(anthropic_api_key="test", output_dir=str(tmp_path))
        reporter = JSONReporter(settings)
        path = reporter.write(full_report)
        data = json.loads(path.read_text(encoding="utf-8"))
        assert isinstance(data, dict)

    def test_json_contains_report_id(self, tmp_path, full_report):
        from config.settings import Settings
        settings = Settings(anthropic_api_key="test", output_dir=str(tmp_path))
        reporter = JSONReporter(settings)
        path = reporter.write(full_report)
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["report_id"] == "TEST01"

    def test_json_contains_area_name(self, tmp_path, full_report):
        from config.settings import Settings
        settings = Settings(anthropic_api_key="test", output_dir=str(tmp_path))
        reporter = JSONReporter(settings)
        path = reporter.write(full_report)
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["area_name"] == "Dubai Marina"

    def test_json_contains_recommendations(self, tmp_path, full_report):
        from config.settings import Settings
        settings = Settings(anthropic_api_key="test", output_dir=str(tmp_path))
        reporter = JSONReporter(settings)
        path = reporter.write(full_report)
        data = json.loads(path.read_text(encoding="utf-8"))
        assert len(data["recommendations"]) == 2

    def test_json_excludes_raw_html(self, tmp_path, full_report):
        from config.settings import Settings
        settings = Settings(anthropic_api_key="test", output_dir=str(tmp_path))
        reporter = JSONReporter(settings)
        path = reporter.write(full_report)
        raw = path.read_text(encoding="utf-8")
        assert "raw_html" not in raw

    def test_json_seo_scores_present(self, tmp_path, full_report):
        from config.settings import Settings
        settings = Settings(anthropic_api_key="test", output_dir=str(tmp_path))
        reporter = JSONReporter(settings)
        path = reporter.write(full_report)
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["seo_score"]["our_total"] == 61.0
        assert data["seo_score"]["competitor_total"] == 84.0
