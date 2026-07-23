"""
agents/router.py
----------------
Conditional edge routing functions for the LangGraph graph.
"""

from __future__ import annotations

import structlog

from agents.state import AgentState

logger = structlog.get_logger(__name__)


def route_after_crawl(state: AgentState) -> str:
    """
    Route after a crawl node completes.
    If there are crawl errors and both contents are missing, go to error.
    Otherwise, continue to analysis.
    """
    errors = state.get("crawl_errors", [])
    has_our = state.get("our_content") is not None
    has_competitor = state.get("competitor_content") is not None

    if errors and not (has_our and has_competitor):
        logger.warning(
            "router.crawl.routing_to_error",
            errors=errors,
            has_our=has_our,
            has_competitor=has_competitor,
        )
        return "error"

    return "continue"
