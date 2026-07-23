"""
utils/retry.py
--------------
Async retry with exponential backoff using tenacity.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

import structlog

logger = structlog.get_logger(__name__)
T = TypeVar("T")


async def with_retry(
    fn: Callable[[], Awaitable[T]],
    max_attempts: int = 3,
    min_wait: float = 1.0,
    max_wait: float = 10.0,
) -> T:
    """
    Execute an async callable with exponential backoff retry.

    Args:
        fn: Async callable to execute.
        max_attempts: Maximum number of attempts (default: 3).
        min_wait: Minimum wait between retries in seconds (default: 1.0).
        max_wait: Maximum wait between retries in seconds (default: 10.0).

    Returns:
        The return value of fn on success.

    Raises:
        The last exception from fn after all retries are exhausted.
    """
    attempt = 0
    last_exc: Exception | None = None

    while attempt < max_attempts:
        try:
            return await fn()
        except Exception as exc:
            attempt += 1
            last_exc = exc
            if attempt >= max_attempts:
                logger.error(
                    "retry.exhausted",
                    attempts=attempt,
                    error=str(exc),
                )
                raise
            wait = min(min_wait * (2 ** (attempt - 1)), max_wait)
            logger.warning(
                "retry.waiting",
                attempt=attempt,
                max_attempts=max_attempts,
                wait_seconds=wait,
                error=str(exc),
            )
            await asyncio.sleep(wait)

    raise last_exc  # type: ignore[misc]
