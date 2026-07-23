"""
tests/test_agents.py
--------------------
Unit tests for agent router logic and state management.
No LangGraph execution — tests routing functions directly.
"""

from __future__ import annotations

from agents.router import route_after_crawl
from agents.state import AgentState


class TestRouter:

    def test_route_continue_when_both_contents_present(self, our_content, competitor_content):
        state: AgentState = {
            "our_content": our_content,
            "competitor_content": competitor_content,
            "crawl_errors": [],
        }
        assert route_after_crawl(state) == "continue"

    def test_route_continue_even_with_minor_errors_if_content_present(
        self, our_content, competitor_content
    ):
        state: AgentState = {
            "our_content": our_content,
            "competitor_content": competitor_content,
            "crawl_errors": ["minor warning"],
        }
        assert route_after_crawl(state) == "continue"

    def test_route_error_when_content_missing_and_errors(self):
        state: AgentState = {
            "crawl_errors": ["Failed to load page"],
        }
        assert route_after_crawl(state) == "error"

    def test_route_error_when_our_content_missing(self, competitor_content):
        state: AgentState = {
            "competitor_content": competitor_content,
            "crawl_errors": ["our_page: timeout"],
        }
        assert route_after_crawl(state) == "error"

    def test_route_error_when_competitor_content_missing(self, our_content):
        state: AgentState = {
            "our_content": our_content,
            "crawl_errors": ["competitor_page: timeout"],
        }
        assert route_after_crawl(state) == "error"

    def test_route_continue_when_no_errors_no_content(self):
        """No errors and no content — continue (crawl may still be running)."""
        state: AgentState = {
            "crawl_errors": [],
        }
        assert route_after_crawl(state) == "continue"


class TestAgentState:

    def test_state_accepts_all_required_fields(self, our_content, competitor_content):
        state: AgentState = {
            "area_name": "Dubai Marina",
            "our_url": "https://oursite.com/dubai-marina",
            "competitor_url": "https://bayut.com/dubai-marina",
            "output_format": "markdown",
            "our_content": our_content,
            "competitor_content": competitor_content,
            "crawl_errors": [],
            "retry_count": 0,
        }
        assert state["area_name"] == "Dubai Marina"
        assert state["retry_count"] == 0

    def test_state_partial_update(self, our_content):
        """State supports partial updates — only set fields you own."""
        state: AgentState = {}
        state["our_content"] = our_content
        assert state["our_content"].url == our_content.url

    def test_state_error_field(self):
        state: AgentState = {"error": "Something went wrong", "crawl_errors": []}
        assert state["error"] == "Something went wrong"
