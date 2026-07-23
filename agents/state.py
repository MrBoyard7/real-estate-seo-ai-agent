"""
agents/state.py
---------------
LangGraph AgentState definition.
All nodes read from and write to this shared state object.
"""

from __future__ import annotations

from typing import TypedDict

from models.analysis import ContentGapAnalysis, Recommendation, SEOScore
from models.page import ExtractedContent
from models.report import SEOReport


class AgentState(TypedDict, total=False):
    """
    Shared state flowing through the LangGraph agent graph.

    Fields are optional (total=False) so nodes can update
    only the fields they're responsible for.
    """

    # --- Input ---
    area_name: str
    our_url: str
    competitor_url: str
    output_format: str  # "markdown" | "json" | "both"

    # --- Crawl outputs ---
    our_content: ExtractedContent
    competitor_content: ExtractedContent
    crawl_errors: list[str]

    # --- Analysis outputs ---
    gap_analysis: ContentGapAnalysis
    seo_score: SEOScore
    recommendations: list[Recommendation]

    # --- Final output ---
    report: SEOReport
    report_path: str

    # --- Control flow ---
    current_step: str
    error: str | None
    retry_count: int
