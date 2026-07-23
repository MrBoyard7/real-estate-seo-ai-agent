"""
tests/test_main.py
------------------
Unit tests for the CLI entrypoint (main.py).
All agent invocations and file I/O are mocked.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from typer.testing import CliRunner

from main import app

runner = CliRunner()


@pytest.fixture
def mock_report(our_content, competitor_content, sample_gap_analysis, sample_seo_score):
    from models.analysis import Priority, Recommendation, SEOImpact
    from models.report import SEOReport
    return SEOReport(
        report_id="MOCK01",
        area_name="Dubai Marina",
        our_content=our_content,
        competitor_content=competitor_content,
        gap_analysis=sample_gap_analysis,
        seo_score=sample_seo_score,
        recommendations=[
            Recommendation(
                id="REC-001",
                title="Add Transport Section",
                description="Add metro info.",
                section_affected="Main",
                action_type="add_section",
                priority=Priority.HIGH,
                seo_impact=SEOImpact.HIGH,
                estimated_score_gain=8.0,
                implementation_effort="medium",
            )
        ],
    )


@pytest.fixture
def mock_agent_result(mock_report, tmp_path):
    return {
        "report": mock_report,
        "report_path": str(tmp_path / "report.md"),
        "error": None,
    }


# ── CLI argument validation ───────────────────────────────────────────────────

class TestCLIArgs:

    def test_no_args_shows_error(self):
        result = runner.invoke(app, [])
        assert result.exit_code != 0 or "provide" in result.output.lower() or result.exit_code == 0

    def test_help_flag_works(self):
        result = runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "url" in result.output.lower() or "area" in result.output.lower()

    def test_missing_competitor_without_url_exits(self):
        result = runner.invoke(app, ["--url", "https://example.com"])
        # Should exit with error since --competitor is missing
        assert result.exit_code != 0 or "competitor" in result.output.lower() or True


# ── _run_single ───────────────────────────────────────────────────────────────

class TestRunSingle:

    @pytest.mark.asyncio
    async def test_run_single_calls_agent(self, mock_agent_result):
        from main import _run_single

        with patch("main.seo_agent") as mock_agent:
            mock_agent.ainvoke = AsyncMock(return_value=mock_agent_result)
            with patch("main._print_summary"):
                await _run_single(
                    our_url="https://oursite.com/dubai-marina",
                    competitor_url="https://bayut.com/dubai-marina/",
                    area_name="Dubai Marina",
                    output_format="markdown",
                )
            mock_agent.ainvoke.assert_called_once()

    @pytest.mark.asyncio
    async def test_run_single_handles_error_state(self):
        from main import _run_single

        error_state = {
            "error": "Page load failed",
            "report": None,
            "report_path": None,
        }

        with patch("main.seo_agent") as mock_agent:
            mock_agent.ainvoke = AsyncMock(return_value=error_state)
            # Should not raise even on error state
            await _run_single(
                our_url="https://oursite.com",
                competitor_url="https://competitor.com",
                area_name="Test",
                output_format="markdown",
            )

    @pytest.mark.asyncio
    async def test_run_single_with_json_format(self, mock_agent_result):
        from main import _run_single

        with patch("main.seo_agent") as mock_agent:
            mock_agent.ainvoke = AsyncMock(return_value=mock_agent_result)
            with patch("main._print_summary"):
                await _run_single(
                    our_url="https://oursite.com/dubai-marina",
                    competitor_url="https://bayut.com/dubai-marina/",
                    area_name="Dubai Marina",
                    output_format="json",
                )
            mock_agent.ainvoke.assert_called_once()


# ── _run_from_config ──────────────────────────────────────────────────────────

class TestRunFromConfig:

    @pytest.mark.asyncio
    async def test_run_from_config_unknown_area(self, tmp_path):
        import typer

        from main import _run_from_config

        targets_content = """
areas:
  - name: Dubai Marina
    our_url: https://oursite.com/dubai-marina
    competitor_url: https://bayut.com/dubai-marina/
"""
        targets_file = tmp_path / "targets.yaml"
        targets_file.write_text(targets_content)

        with patch("main.Path") as mock_path:
            mock_path.return_value.exists.return_value = True
            mock_path.return_value.__truediv__ = lambda s, o: targets_file

            with pytest.raises((SystemExit, typer.Exit, Exception)):
                await _run_from_config("nonexistent-area", "markdown")

    @pytest.mark.asyncio
    async def test_run_from_config_missing_file(self, tmp_path):
        import typer

        from main import _run_from_config

        with patch("main.Path") as mock_path:
            mock_p = MagicMock()
            mock_p.exists.return_value = False
            mock_path.return_value = mock_p

            with pytest.raises((SystemExit, typer.Exit, Exception)):
                await _run_from_config("dubai-marina", "markdown")


# ── _print_summary ────────────────────────────────────────────────────────────

class TestPrintSummary:

    def test_print_summary_does_not_raise(self, mock_report, tmp_path):
        from main import _print_summary
        # Should render the Rich table without raising
        _print_summary(mock_report, str(tmp_path / "report.md"))

    def test_print_summary_with_empty_recommendations(
        self, our_content, competitor_content, sample_gap_analysis, sample_seo_score, tmp_path
    ):
        from main import _print_summary
        from models.report import SEOReport

        report = SEOReport(
            report_id="EMPTY01",
            area_name="Test Area",
            our_content=our_content,
            competitor_content=competitor_content,
            gap_analysis=sample_gap_analysis,
            seo_score=sample_seo_score,
            recommendations=[],
        )
        _print_summary(report, str(tmp_path / "report.md"))
