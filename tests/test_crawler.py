"""
tests/test_crawler.py
---------------------
Unit tests for the ContentExtractor (no network calls).
"""

from __future__ import annotations

import pytest

from crawlers.content_extractor import ContentExtractor

SAMPLE_HTML = """
<!DOCTYPE html>
<html>
<head>
  <title>Dubai Marina Area Guide | TestSite</title>
  <meta name="description" content="Complete guide to Dubai Marina.">
  <link rel="canonical" href="https://testsite.com/dubai-marina">
  <script type="application/ld+json">
    {"@type": "FAQPage", "@context": "https://schema.org", "mainEntity": []}
  </script>
</head>
<body>
  <header><nav><a href="/home">Home</a></nav></header>
  <main>
    <h1>Dubai Marina Area Guide</h1>
    <p>Dubai Marina is a stunning waterfront community in Dubai, UAE.</p>
    <h2>Getting Around</h2>
    <p>The Dubai Metro Red Line serves Dubai Marina.</p>
    <ul>
      <li>Metro: Red Line</li>
      <li>Tram: Dubai Tram</li>
    </ul>
    <h2>FAQs</h2>
    <details>
      <summary>How do I get to Dubai Marina?</summary>
      Take the Red Line metro to DMCC station.
    </details>
    <a href="/properties/dubai-marina">Browse Properties</a>
    <a href="/about">About Us</a>
    <img src="/marina.jpg" alt="Dubai Marina skyline" width="800" height="600">
    <img src="/waterfront.jpg" alt="">
  </main>
  <footer><a href="/sitemap">Sitemap</a></footer>
</body>
</html>
"""


@pytest.fixture
def extractor() -> ContentExtractor:
    return ContentExtractor(url="https://testsite.com/dubai-marina")


@pytest.fixture
def extracted(extractor):
    return extractor.extract(SAMPLE_HTML)


def test_extracts_title(extracted):
    assert extracted.metadata.title == "Dubai Marina Area Guide | TestSite"


def test_extracts_meta_description(extracted):
    assert "Complete guide" in extracted.metadata.meta_description


def test_extracts_canonical(extracted):
    assert extracted.metadata.canonical_url == "https://testsite.com/dubai-marina"


def test_extracts_headings(extracted):
    assert len(extracted.headings) == 3
    assert extracted.headings[0].level == 1
    assert extracted.headings[0].text == "Dubai Marina Area Guide"


def test_h1_count(extracted):
    assert extracted.h1_count == 1


def test_extracts_images(extracted):
    assert len(extracted.images) == 2
    imgs_with_alt = [i for i in extracted.images if i.alt and i.alt.strip()]
    assert len(imgs_with_alt) == 1


def test_image_alt_coverage(extracted):
    # 1 out of 2 images has meaningful alt text
    assert extracted.image_alt_coverage == pytest.approx(0.5)


def test_extracts_internal_links(extracted):
    hrefs = [lnk.href for lnk in extracted.internal_links]
    assert "/properties/dubai-marina" in hrefs


def test_extracts_faq_from_details(extracted):
    assert len(extracted.faqs) >= 1
    faq = extracted.faqs[0]
    assert "How do I get" in faq.question


def test_extracts_schema(extracted):
    assert len(extracted.schema_items) == 1
    assert extracted.schema_items[0].schema_type == "FAQPage"


def test_has_faq_schema(extracted):
    assert extracted.has_faq_schema is True


def test_word_count_positive(extracted):
    assert extracted.word_count > 0


def test_list_count(extracted):
    assert extracted.list_count >= 1


def test_heading_structure_valid(extracted):
    assert extracted.heading_structure_valid is True
