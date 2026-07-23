"""
agents/graph.py
---------------
LangGraph graph definition for the SEO analysis agent.

Graph flow:
  START
    ├─▶ crawl_our_page
    ├─▶ crawl_competitor_page   (parallel with crawl_our_page)
    └─▶ analyze_content_gap     (after both crawls complete)
          └─▶ score_seo
                └─▶ generate_recommendations
                      └─▶ build_report
                            └─▶ END
"""

from __future__ import annotations

import structlog
from langgraph.graph import END, START, StateGraph

from agents.nodes import (
    analyze_content_gap,
    build_report,
    crawl_competitor_page,
    crawl_our_page,
    generate_recommendations,
    score_seo,
)
from agents.router import route_after_crawl
from agents.state import AgentState

logger = structlog.get_logger(__name__)


def build_graph() -> StateGraph:
    """
    Construct and compile the LangGraph SEO agent graph.

    Returns a compiled graph ready to be invoked with an initial AgentState.
    """
    graph = StateGraph(AgentState)

    # ── Register nodes ────────────────────────────────────────────────────────
    graph.add_node("crawl_our_page", crawl_our_page)
    graph.add_node("crawl_competitor_page", crawl_competitor_page)
    graph.add_node("analyze_content_gap", analyze_content_gap)
    graph.add_node("score_seo", score_seo)
    graph.add_node("generate_recommendations", generate_recommendations)
    graph.add_node("build_report", build_report)

    # ── Define edges ──────────────────────────────────────────────────────────

    # Parallel crawl: both crawl nodes start simultaneously from START
    graph.add_edge(START, "crawl_our_page")
    graph.add_edge(START, "crawl_competitor_page")

    # After both crawls, route to analysis or handle errors
    graph.add_conditional_edges(
        "crawl_our_page",
        route_after_crawl,
        {
            "continue": "analyze_content_gap",
            "error": END,
        },
    )
    graph.add_conditional_edges(
        "crawl_competitor_page",
        route_after_crawl,
        {
            "continue": "analyze_content_gap",
            "error": END,
        },
    )

    # Linear chain after analysis
    graph.add_edge("analyze_content_gap", "score_seo")
    graph.add_edge("score_seo", "generate_recommendations")
    graph.add_edge("generate_recommendations", "build_report")
    graph.add_edge("build_report", END)

    logger.info("SEO agent graph compiled successfully")
    return graph.compile()


# Singleton compiled graph for import
seo_agent = build_graph()
