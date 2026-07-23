"""
crawlers/page_crawler.py
------------------------
Async Playwright-based web crawler.
Handles JavaScript-rendered pages, stealth headers,
and structured content extraction via BeautifulSoup.
"""

from __future__ import annotations

import asyncio

import structlog
from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from config.settings import Settings
from crawlers.content_extractor import ContentExtractor
from models.page import ExtractedContent

logger = structlog.get_logger(__name__)


class PageCrawler:
    """
    Async context-manager crawler using Playwright.

    Usage:
        async with PageCrawler(settings) as crawler:
            content = await crawler.crawl("https://example.com/area-guide")
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._playwright = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None

    async def __aenter__(self) -> PageCrawler:
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self.settings.crawler_headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
                "--no-sandbox",
            ],
        )
        self._context = await self._browser.new_context(
            user_agent=self.settings.crawler_user_agent,
            viewport={"width": 1920, "height": 1080},
            locale="en-GB",
            timezone_id="Asia/Dubai",
        )
        # Inject stealth script to avoid bot detection
        await self._context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )
        return self

    async def __aexit__(self, *args: object) -> None:
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    async def crawl(self, url: str) -> ExtractedContent:
        """
        Crawl a single URL and return structured ExtractedContent.

        Args:
            url: The page URL to crawl.

        Returns:
            ExtractedContent with all parsed data.

        Raises:
            RuntimeError: If the browser context is not initialized.
            TimeoutError: If the page fails to load within the timeout.
        """
        if not self._context:
            raise RuntimeError("PageCrawler must be used as an async context manager.")

        logger.info("page_crawler.crawl.start", url=url)

        page: Page = await self._context.new_page()
        try:
            await page.goto(
                url,
                wait_until=self.settings.crawler_wait_for,
                timeout=self.settings.crawler_timeout_ms,
            )

            # Scroll to trigger lazy-loaded content
            await self._scroll_page(page)

            # Respect crawl delay
            await asyncio.sleep(self.settings.crawl_delay_seconds)

            # Extract raw HTML
            html = await page.content()

            # Parse with BeautifulSoup extractor
            extractor = ContentExtractor(url=url)
            content = extractor.extract(html)

            logger.info(
                "page_crawler.crawl.complete",
                url=url,
                word_count=content.word_count,
                images=len(content.images),
                faqs=len(content.faqs),
            )
            return content

        except Exception as exc:
            logger.error("page_crawler.crawl.error", url=url, error=str(exc))
            raise
        finally:
            await page.close()

    @staticmethod
    async def _scroll_page(page: Page) -> None:
        """Scroll down the page in steps to trigger lazy loading."""
        scroll_height = await page.evaluate("document.body.scrollHeight")
        steps = 5
        for i in range(1, steps + 1):
            position = int(scroll_height * i / steps)
            await page.evaluate(f"window.scrollTo(0, {position})")
            await asyncio.sleep(0.3)
        # Scroll back to top
        await page.evaluate("window.scrollTo(0, 0)")
