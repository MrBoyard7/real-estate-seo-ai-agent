"""
agents/nodes.py
---------------
All LangGraph node functions.
Each node receives the full AgentState and returns a partial state update.
"""

from __future__ import annotations

import structlog

from agents.state import AgentState
from analyzers.content_analyzer import ContentAnalyzer
from analyzers.seo_scorer import SEOScorer
from config.settings import get_settings
from crawlers.page_crawler import PageCrawler
from models.report import SEOReport
from reporters.json_reporter import JSONReporter
from reporters.markdown_reporter import MarkdownReporter
from utils.retry import with_retry

logger = structlog.get_logger(__name__)


# ── Crawl Nodes ───────────────────────────────────────────────────────────────


async def crawl_our_page(state: AgentState) -> AgentState:
    """
    Node: Crawl and extract structured content from our area guide page.
    """
    settings = get_settings()
    logger.info("crawl_our_page.start", url=state["our_url"])

    try:
        async with PageCrawler(settings) as crawler:
            content = await with_retry(
                lambda: crawler.crawl(state["our_url"]),
                max_attempts=3,
            )

        logger.info(
            "crawl_our_page.complete",
            url=state["our_url"],
            word_count=content.word_count,
            headings=len(content.headings),
        )
        return {"our_content": content, "current_step": "crawl_our_page"}

    except Exception as exc:
        logger.error("crawl_our_page.error", url=state["our_url"], error=str(exc))
        errors = state.get("crawl_errors", [])
        return {"crawl_errors": errors + [f"our_page: {exc}"], "error": str(exc)}


async def crawl_competitor_page(state: AgentState) -> AgentState:
    """
    Node: Crawl and extract structured content from the competitor's area guide page.
    """
    settings = get_settings()
    logger.info("crawl_competitor_page.start", url=state["competitor_url"])

    try:
        async with PageCrawler(settings) as crawler:
            content = await with_retry(
                lambda: crawler.crawl(state["competitor_url"]),
                max_attempts=3,
            )

        logger.info(
            "crawl_competitor_page.complete",
            url=state["competitor_url"],
            word_count=content.word_count,
            headings=len(content.headings),
        )
        return {"competitor_content": content, "current_step": "crawl_competitor_page"}

    except Exception as exc:
        logger.error(
            "crawl_competitor_page.error",
            url=state["competitor_url"],
            error=str(exc),
        )
        errors = state.get("crawl_errors", [])
        return {"crawl_errors": errors + [f"competitor_page: {exc}"], "error": str(exc)}


# ── Analysis Nodes ────────────────────────────────────────────────────────────


async def analyze_content_gap(state: AgentState) -> AgentState:
    """
    Node: Use LLM to compare our page against competitor and identify content gaps.
    """
    settings = get_settings()
    logger.info("analyze_content_gap.start", area=state.get("area_name"))

    analyzer = ContentAnalyzer(settings)
    gap_analysis = await analyzer.analyze_gap(
        our_content=state["our_content"],
        competitor_content=state["competitor_content"],
    )

    logger.info(
        "analyze_content_gap.complete",
        gaps_found=len(gap_analysis.content_gaps),
        missing_entities=len(gap_analysis.missing_entities),
    )
    return {"gap_analysis": gap_analysis, "current_step": "analyze_content_gap"}


async def score_seo(state: AgentState) -> AgentState:
    """
    Node: Score both pages across 10 SEO factors using the weighted rubric.
    """
    settings = get_settings()
    logger.info("score_seo.start")

    scorer = SEOScorer(settings)
    seo_score = scorer.score(
        our_content=state["our_content"],
        competitor_content=state["competitor_content"],
        gap_analysis=state["gap_analysis"],
    )

    logger.info(
        "score_seo.complete",
        our_score=seo_score.our_total,
        competitor_score=seo_score.competitor_total,
        delta=seo_score.score_delta,
    )
    return {"seo_score": seo_score, "current_step": "score_seo"}


async def generate_recommendations(state: AgentState) -> AgentState:
    """
    Node: Use LLM to generate prioritized, actionable recommendations.
    """
    settings = get_settings()
    logger.info("generate_recommendations.start")

    analyzer = ContentAnalyzer(settings)
    recommendations = await analyzer.generate_recommendations(
        our_content=state["our_content"],
        gap_analysis=state["gap_analysis"],
        seo_score=state["seo_score"],
    )

    logger.info(
        "generate_recommendations.complete",
        count=len(recommendations),
        high_priority=sum(1 for r in recommendations if r.priority.value == "high"),
    )
    return {"recommendations": recommendations, "current_step": "generate_recommendations"}


# ── Report Node ───────────────────────────────────────────────────────────────


async def build_report(state: AgentState) -> AgentState:
    """
    Node: Assemble the final SEOReport and write it to disk.
    """
    settings = get_settings()
    logger.info("build_report.start", format=state.get("output_format", "markdown"))

    import uuid
    from datetime import datetime

    report = SEOReport(
        report_id=str(uuid.uuid4())[:8].upper(),
        generated_at=datetime.utcnow(),
        area_name=state.get("area_name", "Unknown Area"),
        our_content=state["our_content"],
        competitor_content=state["competitor_content"],
        gap_analysis=state["gap_analysis"],
        seo_score=state["seo_score"],
        recommendations=state["recommendations"],
    )

    output_format = state.get("output_format", "markdown")
    report_path = None

    if output_format in ("markdown", "both"):
        reporter = MarkdownReporter(settings)
        report_path = reporter.write(report)
        logger.info("build_report.markdown_written", path=report_path)

    if output_format in ("json", "both"):
        reporter = JSONReporter(settings)
        json_path = reporter.write(report)
        logger.info("build_report.json_written", path=json_path)
        if report_path is None:
            report_path = json_path

    return {
        "report": report,
        "report_path": str(report_path),
        "current_step": "build_report",
    }
