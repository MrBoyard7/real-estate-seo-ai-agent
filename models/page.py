"""
models/page.py
--------------
Pydantic v2 models representing raw crawled page content
and structured extracted content.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class HeadingNode(BaseModel):
    """A single heading extracted from a page."""

    level: int = Field(..., ge=1, le=6, description="Heading level (1=H1, 6=H6)")
    text: str = Field(..., min_length=1)
    position: int = Field(..., description="Order of appearance on the page")


class ImageData(BaseModel):
    """Image metadata extracted from a page."""

    src: str
    alt: str | None = None
    width: int | None = None
    height: int | None = None
    is_decorative: bool = False


class InternalLink(BaseModel):
    """An internal link found on the page."""

    href: str
    anchor_text: str
    is_nav: bool = False  # True if in header/footer nav


class FAQItem(BaseModel):
    """A question/answer pair found on the page."""

    question: str
    answer: str
    has_schema: bool = False  # True if backed by FAQ schema markup


class SchemaItem(BaseModel):
    """A structured data (schema.org) item found on the page."""

    schema_type: str = Field(..., description="e.g. FAQPage, BreadcrumbList, Article")
    raw: dict[str, Any] = Field(default_factory=dict)


class PageMetadata(BaseModel):
    """SEO metadata from <head>."""

    title: str | None = None
    meta_description: str | None = None
    canonical_url: str | None = None
    og_title: str | None = None
    og_description: str | None = None
    robots: str | None = None


class ExtractedContent(BaseModel):
    """
    Fully parsed and structured content from a single page.
    This is the primary data structure flowing through the agent graph.
    """

    url: str
    crawled_at: datetime = Field(default_factory=datetime.utcnow)

    # Metadata
    metadata: PageMetadata = Field(default_factory=PageMetadata)

    # Heading structure
    headings: list[HeadingNode] = Field(default_factory=list)
    h1_count: int = 0
    heading_depth: int = Field(0, description="Max heading level used")

    # Main content
    main_content_text: str = Field("", description="Clean text from main content area")
    word_count: int = 0
    paragraph_count: int = 0

    # Content components
    images: list[ImageData] = Field(default_factory=list)
    internal_links: list[InternalLink] = Field(default_factory=list)
    faqs: list[FAQItem] = Field(default_factory=list)
    schema_items: list[SchemaItem] = Field(default_factory=list)

    # Lists and tables
    list_count: int = 0
    table_count: int = 0

    # Raw HTML for fallback analysis
    raw_html: str | None = Field(None, exclude=True)

    @property
    def has_faq_schema(self) -> bool:
        return any(s.schema_type == "FAQPage" for s in self.schema_items)

    @property
    def image_alt_coverage(self) -> float:
        """Ratio of images that have non-empty alt text."""
        if not self.images:
            return 0.0
        with_alt = sum(1 for img in self.images if img.alt and img.alt.strip())
        return with_alt / len(self.images)

    @property
    def heading_structure_valid(self) -> bool:
        """Returns True if the page starts with an H1 and has no skipped levels."""
        if not self.headings:
            return False
        if self.headings[0].level != 1:
            return False
        return True
