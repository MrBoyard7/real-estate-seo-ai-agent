"""
crawlers/content_extractor.py
------------------------------
BeautifulSoup-based structured content extractor.
Parses raw HTML into an ExtractedContent model.
"""

from __future__ import annotations

import json
import re

import structlog
from bs4 import BeautifulSoup, Tag

from models.page import (
    ExtractedContent,
    FAQItem,
    HeadingNode,
    ImageData,
    InternalLink,
    PageMetadata,
    SchemaItem,
)

logger = structlog.get_logger(__name__)

# Selectors for main content (in priority order)
MAIN_CONTENT_SELECTORS = [
    "main",
    "article",
    '[role="main"]',
    "#main-content",
    ".main-content",
    ".page-content",
    ".article-body",
    "#content",
]

# Elements to strip from content before text extraction
NOISE_TAGS = ["script", "style", "noscript", "header", "footer", "nav", "aside"]


class ContentExtractor:
    """Extracts structured SEO-relevant content from raw HTML."""

    def __init__(self, url: str) -> None:
        self.url = url
        self._domain = self._extract_domain(url)

    def extract(self, html: str) -> ExtractedContent:
        """Parse HTML and return fully populated ExtractedContent."""
        soup = BeautifulSoup(html, "lxml")

        content = ExtractedContent(
            url=self.url,
            metadata=self._extract_metadata(soup),
            headings=self._extract_headings(soup),
            images=self._extract_images(soup),
            internal_links=self._extract_internal_links(soup),
            faqs=self._extract_faqs(soup),
            schema_items=self._extract_schema(soup),
            raw_html=html,
        )

        # Extract main content text
        main_text = self._extract_main_text(soup)
        content.main_content_text = main_text
        content.word_count = len(main_text.split())
        content.paragraph_count = len(re.findall(r"\n\n+", main_text)) + 1

        # Derived counts
        content.h1_count = sum(1 for h in content.headings if h.level == 1)
        content.heading_depth = max((h.level for h in content.headings), default=0)
        content.list_count = len(soup.find_all(["ul", "ol"]))
        content.table_count = len(soup.find_all("table"))

        return content

    # ── Private extraction methods ────────────────────────────────────────────

    def _extract_metadata(self, soup: BeautifulSoup) -> PageMetadata:
        def meta(name: str | None = None, prop: str | None = None) -> str | None:
            if name:
                tag = soup.find("meta", attrs={"name": name})
            elif prop:
                tag = soup.find("meta", attrs={"property": prop})
            else:
                return None
            return tag.get("content") if tag else None  # type: ignore[return-value]

        canonical = soup.find("link", rel="canonical")
        return PageMetadata(
            title=soup.title.string.strip() if soup.title else None,
            meta_description=meta(name="description"),
            canonical_url=canonical.get("href") if canonical else None,  # type: ignore[union-attr]
            og_title=meta(prop="og:title"),
            og_description=meta(prop="og:description"),
            robots=meta(name="robots"),
        )

    def _extract_headings(self, soup: BeautifulSoup) -> list[HeadingNode]:
        headings = []
        for position, tag in enumerate(soup.find_all(re.compile(r"^h[1-6]$"))):
            level = int(tag.name[1])
            text = tag.get_text(strip=True)
            if text:
                headings.append(HeadingNode(level=level, text=text, position=position))
        return headings

    def _extract_images(self, soup: BeautifulSoup) -> list[ImageData]:
        images = []
        for img in soup.find_all("img"):
            src = img.get("src") or img.get("data-src") or ""
            if not src or src.startswith("data:"):
                continue
            images.append(
                ImageData(
                    src=src,
                    alt=img.get("alt"),
                    width=self._to_int(img.get("width")),
                    height=self._to_int(img.get("height")),
                    is_decorative=img.get("role") == "presentation",
                )
            )
        return images

    def _extract_internal_links(self, soup: BeautifulSoup) -> list[InternalLink]:
        links = []
        nav_containers = soup.find_all(["nav", "header", "footer"])
        nav_links: set[str] = set()
        for container in nav_containers:
            for a in container.find_all("a", href=True):
                nav_links.add(a["href"])

        for a in soup.find_all("a", href=True):
            href: str = a["href"]
            if href.startswith("/") or self._domain in href:
                text = a.get_text(strip=True)
                if text:
                    links.append(
                        InternalLink(
                            href=href,
                            anchor_text=text,
                            is_nav=href in nav_links,
                        )
                    )
        return links

    def _extract_faqs(self, soup: BeautifulSoup) -> list[FAQItem]:
        """
        Extract FAQs from both semantic HTML patterns and schema markup.
        Looks for details/summary, dl/dt/dd, and common FAQ CSS classes.
        """
        faqs: list[FAQItem] = []

        # Pattern 1: <details><summary>Q</summary>A</details>
        for details in soup.find_all("details"):
            summary = details.find("summary")
            if summary:
                question = summary.get_text(strip=True)
                summary.decompose()
                answer = details.get_text(strip=True)
                if question and answer:
                    faqs.append(FAQItem(question=question, answer=answer))

        # Pattern 2: Common FAQ class patterns
        faq_patterns = [".faq", ".accordion", '[class*="faq"]', '[class*="accordion"]']
        for selector in faq_patterns:
            for item in soup.select(selector):
                qs = item.find(re.compile(r"^h[2-4]$")) or item.find(class_=re.compile("question"))
                ans = item.find(class_=re.compile("answer|content|body"))
                if qs and ans:
                    faqs.append(
                        FAQItem(
                            question=qs.get_text(strip=True),
                            answer=ans.get_text(strip=True),
                        )
                    )

        return faqs

    def _extract_schema(self, soup: BeautifulSoup) -> list[SchemaItem]:
        schemas = []
        for script in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(script.string or "")
                items = data if isinstance(data, list) else [data]
                for item in items:
                    schema_type = item.get("@type", "Unknown")
                    schemas.append(SchemaItem(schema_type=schema_type, raw=item))
            except (json.JSONDecodeError, AttributeError):
                continue
        return schemas

    def _extract_main_text(self, soup: BeautifulSoup) -> str:
        # Try known main content selectors first
        for selector in MAIN_CONTENT_SELECTORS:
            main = soup.select_one(selector)
            if main:
                return self._clean_text(main)

        # Fallback: strip noise and use body
        for tag in soup.find_all(NOISE_TAGS):
            tag.decompose()
        return self._clean_text(soup.body or soup)

    @staticmethod
    def _clean_text(element: Tag | BeautifulSoup) -> str:
        text = element.get_text(separator="\n")
        # Collapse multiple blank lines
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @staticmethod
    def _extract_domain(url: str) -> str:
        match = re.search(r"https?://([^/]+)", url)
        return match.group(1) if match else ""

    @staticmethod
    def _to_int(value: str | None) -> int | None:
        try:
            return int(value) if value else None
        except (ValueError, TypeError):
            return None
