"""
config/settings.py
------------------
Application settings managed by Pydantic Settings.
All values can be overridden via environment variables or .env file.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Central configuration object.
    Values are loaded from environment variables (case-insensitive)
    or from a .env file in the project root.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── LLM ──────────────────────────────────────────────────────────────────
    anthropic_api_key: str = Field(..., description="Anthropic API key")
    llm_model: str = Field(
        default="claude-3-5-sonnet-20241022",
        description="Claude model to use for analysis",
    )
    llm_max_tokens: int = Field(default=4096)

    # ── Crawler ───────────────────────────────────────────────────────────────
    crawler_headless: bool = Field(default=True)
    crawler_timeout_ms: int = Field(default=30_000)
    crawler_wait_for: str = Field(default="networkidle")
    crawler_user_agent: str = Field(
        default=(
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/125.0.0.0 Safari/537.36"
        )
    )
    crawl_delay_seconds: float = Field(default=2.0)
    max_concurrent_crawls: int = Field(default=2)

    # ── Output ────────────────────────────────────────────────────────────────
    output_format: str = Field(default="markdown")
    output_dir: str = Field(default="./reports")

    # ── Logging ───────────────────────────────────────────────────────────────
    log_level: str = Field(default="INFO")
    log_format: str = Field(default="console")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached Settings singleton."""
    return Settings()  # type: ignore[call-arg]
