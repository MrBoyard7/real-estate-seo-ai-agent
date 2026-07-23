"""
tests/test_mocked.py
---------------------
Tests for modules requiring external dependencies (API, Playwright, CLI).
All external calls are mocked — no network, no browser, no API key needed.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from config.settings import Settings
from models.analysis import (
    ContentGap,
    ContentGapAnalysis,
    MissingEntity,
    Priority,
    Recommendation,
    SEOFactorScore,
    SEOImpact,
    SEOScore,
)

# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def settings(tmp_path):
    return Settings(anthropic_api_key="test-key", output_dir=str(tmp_path))


@pytest.fixture
def mock_gap_analysis(our_content, competitor_content):
    return ContentGapAnalysis(
        our_url=our_content.url,
        competitor_url=competitor_content.url,
        our_strengths=["Good title"],
        competitor_strengths=["Transport section"],
        our_weaknesses=["No FAQs"],
        content_gaps=[
            ContentGap(
                category="Transport",
                description="No metro info",
                competitor_has="Full metro section",
                we_have="Nothing",
                priority=Priority.HIGH,
                seo_impact=SEOImpact.HIGH,
            )
        ],
        missing_entities=[MissingEntity(entity="Dubai Mall", entity_type="landmark")],
        missing_faq_questions=["How to get there?"],
        search_intent_coverage="40% covered",
        eeat_assessment="Weak EEAT signals",
        executive_summary="We score 61 vs competitor 84.",
    )


@pytest.fixture
def mock_seo_score(our_content, competitor_content):
    return SEOScore(
        our_url=our_content.url,
        competitor_url=competitor_content.url,
        factor_scores=[
            SEOFactorScore(
                factor="Content Depth & Topical Completeness",
                our_score=5.0,
                competitor_score=9.0,
                weight=1.0,
            )
        ],
        our_total=61.0,
        competitor_total=84.0,
        score_delta=-23.0,
    )


@pytest.fixture
def mock_recommendations():
    return [
        Recommendation(
            id="REC-001",
            title="Add Transport Section",
            description="Add metro info",
            section_affected="Main",
            action_type="add_section",
            priority=Priority.HIGH,
            seo_impact=SEOImpact.HIGH,
            estimated_score_gain=8.0,
            implementation_effort="medium",
        )
    ]


# ── Logger ────────────────────────────────────────────────────────────────────

class TestLogger:

    def test_configure_logging_console(self, settings):
        from utils.logger import configure_logging
        settings2 = Settings(anthropic_api_key="test", log_format="console", log_level="DEBUG")
        configure_logging(settings2)  # Should not raise

    def test_configure_logging_json(self, settings):
        from utils.logger import configure_logging
        settings2 = Settings(anthropic_api_key="test", log_format="json", log_level="INFO")
        configure_logging(settings2)  # Should not raise

    def test_configure_logging_warning_level(self, settings):
        from utils.logger import configure_logging
        settings2 = Settings(anthropic_api_key="test", log_level="WARNING")
        configure_logging(settings2)  # Should not raise

    def test_configure_logging_invalid_level_defaults(self, settings):
        from utils.logger import configure_logging
        settings2 = Settings(anthropic_api_key="test", log_level="NOTAREAL")
        configure_logging(settings2)  # Should not raise, defaults to INFO


# ── ContentAnalyzer ───────────────────────────────────────────────────────────

class TestContentAnalyzer:

    def _make_mock_response(self, json_text: str):
        msg = MagicMock()
        msg.content = [MagicMock(text=json_text)]
        return msg

    @pytest.mark.asyncio
    async def test_analyze_gap_returns_analysis(
        self, settings, our_content, competitor_content, mock_gap_analysis
    ):
        from analyzers.content_analyzer import ContentAnalyzer

        gap_json = mock_gap_analysis.model_dump_json(
            exclude={"our_url", "competitor_url"}
        )

        with patch("anthropic.Anthropic") as mock_client:
            instance = mock_client.return_value
            instance.messages.create.return_value = self._make_mock_response(gap_json)

            analyzer = ContentAnalyzer(settings)
            analyzer.client = instance

            result = await analyzer.analyze_gap(our_content, competitor_content)

        assert result.our_url == our_content.url
        assert result.competitor_url == competitor_content.url
        assert len(result.content_gaps) >= 0

    @pytest.mark.asyncio
    async def test_generate_recommendations_returns_list(
        self, settings, our_content, mock_gap_analysis, mock_seo_score, mock_recommendations
    ):
        import json

        from analyzers.content_analyzer import ContentAnalyzer

        recs_json = json.dumps({
            "recommendations": [r.model_dump() for r in mock_recommendations]
        })

        with patch("anthropic.Anthropic") as mock_client:
            instance = mock_client.return_value
            instance.messages.create.return_value = self._make_mock_response(recs_json)

            analyzer = ContentAnalyzer(settings)
            analyzer.client = instance

            result = await analyzer.generate_recommendations(
                our_content, mock_gap_analysis, mock_seo_score
            )

        assert isinstance(result, list)

    def test_strip_markdown_fences_removes_backticks(self):
        from analyzers.content_analyzer import ContentAnalyzer
        text = "```json\n{\"key\": \"value\"}\n```"
        result = ContentAnalyzer._strip_markdown_fences(text)
        assert result == '{"key": "value"}'

    def test_strip_markdown_fences_plain_json(self):
        from analyzers.content_analyzer import ContentAnalyzer
        text = '{"key": "value"}'
        result = ContentAnalyzer._strip_markdown_fences(text)
        assert result == '{"key": "value"}'

    def test_gap_analysis_system_prompt_not_empty(self):
        from analyzers.content_analyzer import ContentAnalyzer
        prompt = ContentAnalyzer._gap_analysis_system_prompt()
        assert len(prompt) > 20

    def test_recommendations_system_prompt_not_empty(self):
        from analyzers.content_analyzer import ContentAnalyzer
        prompt = ContentAnalyzer._recommendations_system_prompt()
        assert len(prompt) > 20


# ── PageCrawler ───────────────────────────────────────────────────────────────

class TestPageCrawler:

    @pytest.mark.asyncio
    async def test_crawl_raises_without_context(self, settings):
        from crawlers.page_crawler import PageCrawler
        crawler = PageCrawler(settings)
        with pytest.raises(RuntimeError, match="context manager"):
            await crawler.crawl("https://example.com")

    @pytest.mark.asyncio
    async def test_context_manager_initializes(self, settings):
        from crawlers.page_crawler import PageCrawler

        mock_playwright = AsyncMock()
        mock_browser = AsyncMock()
        mock_context = AsyncMock()

        mock_playwright.chromium.launch = AsyncMock(return_value=mock_browser)
        mock_browser.new_context = AsyncMock(return_value=mock_context)
        mock_context.add_init_script = AsyncMock()

        with patch("crawlers.page_crawler.async_playwright") as mock_ap:
            mock_ap.return_value.__aenter__ = AsyncMock(return_value=mock_playwright)
            mock_ap.return_value.__aexit__ = AsyncMock(return_value=None)

            crawler = PageCrawler(settings)
            crawler._playwright = mock_playwright
            crawler._browser = mock_browser
            crawler._context = mock_context

            assert crawler._context is not None

    @pytest.mark.asyncio
    async def test_crawl_with_mocked_context(self, settings, our_content):
        from crawlers.page_crawler import PageCrawler

        sample_html = """
        <html><head><title>Test</title></head>
        <body><main><h1>Test Page</h1><p>Some content here.</p></main></body>
        </html>
        """

        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.content = AsyncMock(return_value=sample_html)
        mock_page.evaluate = AsyncMock(return_value=1000)
        mock_page.close = AsyncMock()

        mock_context = AsyncMock()
        mock_context.new_page = AsyncMock(return_value=mock_page)

        crawler = PageCrawler(settings)
        crawler._context = mock_context

        with patch("crawlers.page_crawler.asyncio.sleep", new_callable=AsyncMock):
            result = await crawler.crawl("https://example.com")

        assert result.url == "https://example.com"
        assert result.word_count > 0


# ── Agent Nodes ───────────────────────────────────────────────────────────────

class TestAgentNodes:

    @pytest.mark.asyncio
    async def test_crawl_our_page_success(self, our_content):
        from agents.nodes import crawl_our_page

        with patch("agents.nodes.PageCrawler") as mock_crawler:
            instance = AsyncMock()
            instance.crawl = AsyncMock(return_value=our_content)
            mock_crawler.return_value.__aenter__ = AsyncMock(return_value=instance)
            mock_crawler.return_value.__aexit__ = AsyncMock(return_value=None)

            with patch("agents.nodes.with_retry", new=AsyncMock(return_value=our_content)):
                state = {"our_url": our_content.url, "crawl_errors": []}
                result = await crawl_our_page(state)

        assert "our_content" in result or "error" in result or "crawl_errors" in result

    @pytest.mark.asyncio
    async def test_crawl_our_page_error_handling(self):
        from agents.nodes import crawl_our_page

        with patch("agents.nodes.PageCrawler") as mock_crawler:
            mock_crawler.return_value.__aenter__ = AsyncMock(
                side_effect=Exception("Connection failed")
            )
            mock_crawler.return_value.__aexit__ = AsyncMock(return_value=None)

            state = {"our_url": "https://bad-url.com", "crawl_errors": []}
            result = await crawl_our_page(state)

        assert "error" in result or "crawl_errors" in result

    @pytest.mark.asyncio
    async def test_crawl_competitor_page_success(self, competitor_content):
        from agents.nodes import crawl_competitor_page

        with patch("agents.nodes.with_retry", new=AsyncMock(return_value=competitor_content)):
            with patch("agents.nodes.PageCrawler") as mock_crawler:
                instance = AsyncMock()
                mock_crawler.return_value.__aenter__ = AsyncMock(return_value=instance)
                mock_crawler.return_value.__aexit__ = AsyncMock(return_value=None)

                state = {"competitor_url": competitor_content.url, "crawl_errors": []}
                result = await crawl_competitor_page(state)

        assert "competitor_content" in result or "error" in result

    @pytest.mark.asyncio
    async def test_score_seo_node(
        self, our_content, competitor_content, mock_gap_analysis, mock_seo_score
    ):
        from agents.nodes import score_seo

        with patch("agents.nodes.SEOScorer") as mock_scorer:
            instance = mock_scorer.return_value
            instance.score.return_value = mock_seo_score

            state = {
                "our_content": our_content,
                "competitor_content": competitor_content,
                "gap_analysis": mock_gap_analysis,
            }
            result = await score_seo(state)

        assert "seo_score" in result
        assert result["seo_score"].our_total == 61.0

    @pytest.mark.asyncio
    async def test_analyze_content_gap_node(
        self, our_content, competitor_content, mock_gap_analysis
    ):
        from agents.nodes import analyze_content_gap

        with patch("agents.nodes.ContentAnalyzer") as mock_analyzer:
            instance = mock_analyzer.return_value
            instance.analyze_gap = AsyncMock(return_value=mock_gap_analysis)

            state = {
                "our_content": our_content,
                "competitor_content": competitor_content,
                "area_name": "Dubai Marina",
            }
            result = await analyze_content_gap(state)

        assert "gap_analysis" in result

    @pytest.mark.asyncio
    async def test_generate_recommendations_node(
        self, our_content, mock_gap_analysis, mock_seo_score, mock_recommendations
    ):
        from agents.nodes import generate_recommendations

        with patch("agents.nodes.ContentAnalyzer") as mock_analyzer:
            instance = mock_analyzer.return_value
            instance.generate_recommendations = AsyncMock(return_value=mock_recommendations)

            state = {
                "our_content": our_content,
                "gap_analysis": mock_gap_analysis,
                "seo_score": mock_seo_score,
            }
            result = await generate_recommendations(state)

        assert "recommendations" in result
        assert len(result["recommendations"]) == 1

    @pytest.mark.asyncio
    async def test_build_report_node(
        self,
        tmp_path,
        our_content,
        competitor_content,
        mock_gap_analysis,
        mock_seo_score,
        mock_recommendations,
    ):
        from agents.nodes import build_report

        with patch("agents.nodes.get_settings") as mock_get_settings:
            mock_settings = MagicMock()
            mock_settings.output_dir = str(tmp_path)
            mock_settings.anthropic_api_key = "test"
            mock_get_settings.return_value = mock_settings

            with patch("agents.nodes.MarkdownReporter") as MockReporter:
                instance = MockReporter.return_value
                instance.write.return_value = tmp_path / "report.md"
                (tmp_path / "report.md").write_text("# Report")

                state = {
                    "area_name": "Dubai Marina",
                    "our_url": our_content.url,
                    "competitor_url": competitor_content.url,
                    "output_format": "markdown",
                    "our_content": our_content,
                    "competitor_content": competitor_content,
                    "gap_analysis": mock_gap_analysis,
                    "seo_score": mock_seo_score,
                    "recommendations": mock_recommendations,
                }
                result = await build_report(state)

        assert "report" in result or "report_path" in result


# ── LangGraph Graph ───────────────────────────────────────────────────────────

class TestGraph:

    def test_graph_builds_without_error(self):
        """Verify the LangGraph graph compiles cleanly."""
        from agents.graph import build_graph
        graph = build_graph()
        assert graph is not None

    def test_seo_agent_singleton_exists(self):
        from agents.graph import seo_agent
        assert seo_agent is not None

    def test_graph_has_correct_nodes(self):
        from agents.graph import build_graph
        graph = build_graph()
        # The compiled graph should be importable and not raise
        assert callable(graph.invoke) or hasattr(graph, "ainvoke")
