"""
tests/test_utils.py
--------------------
Unit tests for config settings and retry utility.
"""

from __future__ import annotations

import pytest

from config.settings import Settings


class TestSettings:

    def test_default_model(self):
        s = Settings(anthropic_api_key="test-key")
        assert s.llm_model == "claude-3-5-sonnet-20241022"

    def test_default_max_tokens(self):
        s = Settings(anthropic_api_key="test-key")
        assert s.llm_max_tokens == 4096

    def test_default_headless(self):
        s = Settings(anthropic_api_key="test-key")
        assert s.crawler_headless is True

    def test_default_timeout(self):
        s = Settings(anthropic_api_key="test-key")
        assert s.crawler_timeout_ms == 30_000

    def test_default_output_format(self):
        s = Settings(anthropic_api_key="test-key")
        assert s.output_format == "markdown"

    def test_default_output_dir(self):
        s = Settings(anthropic_api_key="test-key")
        assert s.output_dir == "./reports"

    def test_default_log_level(self):
        s = Settings(anthropic_api_key="test-key")
        assert s.log_level == "INFO"

    def test_default_crawl_delay(self):
        s = Settings(anthropic_api_key="test-key")
        assert s.crawl_delay_seconds == 2.0

    def test_custom_values(self):
        s = Settings(
            anthropic_api_key="sk-test",
            llm_max_tokens=2048,
            crawler_headless=False,
            output_format="json",
        )
        assert s.llm_max_tokens == 2048
        assert s.crawler_headless is False
        assert s.output_format == "json"

    def test_api_key_set(self):
        s = Settings(anthropic_api_key="sk-ant-mykey")
        assert s.anthropic_api_key == "sk-ant-mykey"

    def test_max_concurrent_crawls_default(self):
        s = Settings(anthropic_api_key="test-key")
        assert s.max_concurrent_crawls == 2


class TestRetry:

    @pytest.mark.asyncio
    async def test_success_on_first_attempt(self):
        from utils.retry import with_retry
        call_count = 0

        async def fn():
            nonlocal call_count
            call_count += 1
            return "ok"

        result = await with_retry(fn, max_attempts=3)
        assert result == "ok"
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_retries_on_failure_then_succeeds(self):
        from utils.retry import with_retry
        call_count = 0

        async def fn():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("Temporary error")
            return "success"

        result = await with_retry(fn, max_attempts=3, min_wait=0.01, max_wait=0.05)
        assert result == "success"
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_raises_after_max_attempts(self):
        from utils.retry import with_retry

        async def fn():
            raise ConnectionError("Always fails")

        with pytest.raises(ConnectionError):
            await with_retry(fn, max_attempts=2, min_wait=0.01, max_wait=0.05)

    @pytest.mark.asyncio
    async def test_returns_value_from_fn(self):
        from utils.retry import with_retry

        async def fn():
            return {"key": "value"}

        result = await with_retry(fn)
        assert result == {"key": "value"}

    @pytest.mark.asyncio
    async def test_single_attempt_success(self):
        from utils.retry import with_retry

        async def fn():
            return 42

        result = await with_retry(fn, max_attempts=1)
        assert result == 42

    @pytest.mark.asyncio
    async def test_single_attempt_failure(self):
        from utils.retry import with_retry

        async def fn():
            raise RuntimeError("Fail")

        with pytest.raises(RuntimeError):
            await with_retry(fn, max_attempts=1, min_wait=0.01)
