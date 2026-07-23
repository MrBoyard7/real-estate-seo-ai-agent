# 🏙️ Real Estate SEO AI Agent

<p align="center">
  <!-- CI & Quality -->
  <img src="https://img.shields.io/badge/Tests-121%20passed-brightgreen?style=for-the-badge&logo=pytest&logoColor=white"/>
  <a href="https://codecov.io/gh/MrBoyard7/real-estate-seo-ai-agent"><img src="https://codecov.io/gh/MrBoyard7/real-estate-seo-ai-agent/branch/main/graph/badge.svg"/></a>
  <img src="https://img.shields.io/badge/Coverage-96%25-brightgreen?style=for-the-badge&logo=codecov&logoColor=white"/>
  <img src="https://img.shields.io/badge/Ruff-passing-red?style=for-the-badge&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/mypy-passing-blue?style=for-the-badge&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
</p>

<p align="center">
  <!-- Stack -->
  <img src="https://img.shields.io/badge/LangGraph-0.2+-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white"/>
  <img src="https://img.shields.io/badge/Playwright-1.44+-2EAD33?style=for-the-badge&logo=playwright&logoColor=white"/>
  <img src="https://img.shields.io/badge/Claude%203.5-Sonnet-6B46C1?style=for-the-badge&logo=anthropic&logoColor=white"/>
  <img src="https://img.shields.io/badge/Pydantic-v2-E92063?style=for-the-badge&logo=pydantic&logoColor=white"/>
  <img src="https://img.shields.io/badge/BeautifulSoup-4.12-orange?style=for-the-badge&logo=python&logoColor=white"/>
</p>

<p align="center">
  <!-- Meta -->
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge"/>
  <img src="https://img.shields.io/badge/Version-1.0.0-informational?style=for-the-badge"/>
  <img src="https://img.shields.io/badge/Status-Active-success?style=for-the-badge"/>
  <img src="https://img.shields.io/badge/PRs-Welcome-brightgreen?style=for-the-badge"/>
  <img src="https://img.shields.io/badge/Made%20by-MrBoyard7-black?style=for-the-badge&logo=github&logoColor=white"/>
</p>

> **An autonomous AI agent that crawls, analyzes, and generates actionable SEO recommendations for real estate area guide pages — powered by LangGraph and Claude 3.5 Sonnet.**

---

## 📌 Overview

This agent was built to solve a specific, high-value problem in the UAE real estate market: **how do you systematically outrank competitors like Bayut and Property Finder on area guide keywords** such as *Dubai Marina*, *Downtown Dubai*, or *Palm Jumeirah*?

The answer is a multi-step AI pipeline that:

1. **Crawls** your area guide pages and competitor equivalents using Playwright
2. **Extracts** structured content (headings, FAQs, schema, internal links, images, metadata)
3. **Compares** both pages using an LLM to identify content gaps, weak sections, and missing entities
4. **Evaluates** SEO quality across 10+ factors with a scoring model
5. **Generates** a prioritized, actionable report in Markdown and JSON

This is not a simple scraper. It is a **stateful AI agent** built with LangGraph, capable of multi-step reasoning, structured output parsing, and parallel competitor analysis.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     LangGraph Agent Graph                    │
│                                                             │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐             │
│  │  Crawl   │───▶│  Parse   │───▶│ Analyze  │             │
│  │  Node    │    │  Node    │    │  Node    │             │
│  └──────────┘    └──────────┘    └──────────┘             │
│       │                               │                     │
│       ▼                               ▼                     │
│  ┌──────────┐                   ┌──────────┐              │
│  │Competitor│                   │   SEO    │              │
│  │  Crawl   │                   │  Score   │              │
│  │  Node    │                   │  Node    │              │
│  └──────────┘                   └──────────┘              │
│                                       │                     │
│                                       ▼                     │
│                                 ┌──────────┐              │
│                                 │  Report  │              │
│                                 │  Node    │              │
│                                 └──────────┘              │
└─────────────────────────────────────────────────────────────┘
```

### Module Breakdown

| Module | Description |
|--------|-------------|
| `agents/` | LangGraph graph definition, nodes, and state management |
| `crawlers/` | Playwright-based async web scrapers for any real estate portal |
| `analyzers/` | LLM-powered content comparison and SEO scoring logic |
| `reporters/` | Structured Markdown and JSON report generators |
| `models/` | Pydantic models for all data structures |
| `prompts/` | All LLM prompt templates (versioned and documented) |
| `config/` | Settings, environment management, crawl targets |
| `utils/` | Logging, retry logic, token counting helpers |

---

## ✨ Key Features

- 🤖 **Stateful LangGraph agent** with conditional routing and parallel execution
- 🕷️ **Async Playwright crawler** handles JS-rendered pages, anti-bot resilience
- 🧠 **Claude 3.5 Sonnet** for multi-dimension content gap analysis
- 📊 **10-factor SEO scoring model** with weighted rubrics
- 🏗️ **Structured extraction** of H1–H6, FAQs, schema.org, internal links, images
- 📝 **Prioritized recommendations** with estimated SEO impact (High/Medium/Low)
- 🔄 **Configurable** for any real estate market or website
- 📦 **Pydantic v2** models throughout for type safety
- 🧪 **pytest test suite** with fixtures and mocked LLM responses

---

## 📂 Project Structure

```
real-estate-seo-ai-agent/
│
├── agents/
│   ├── __init__.py
│   ├── graph.py              # LangGraph graph definition
│   ├── nodes.py              # All graph nodes (crawl, analyze, score, report)
│   ├── state.py              # AgentState TypedDict
│   └── router.py             # Conditional edge logic
│
├── crawlers/
│   ├── __init__.py
│   ├── base_crawler.py       # Abstract async crawler
│   ├── page_crawler.py       # Main Playwright-based page crawler
│   └── content_extractor.py  # BeautifulSoup structured content extraction
│
├── analyzers/
│   ├── __init__.py
│   ├── content_analyzer.py   # LLM content gap analysis
│   ├── seo_scorer.py         # 10-factor SEO scoring engine
│   └── entity_extractor.py   # Named entity and semantic coverage analysis
│
├── reporters/
│   ├── __init__.py
│   ├── markdown_reporter.py  # Full Markdown report generator
│   └── json_reporter.py      # Structured JSON output
│
├── models/
│   ├── __init__.py
│   ├── page.py               # PageContent, ExtractedContent models
│   ├── analysis.py           # ContentGap, SEOScore, Recommendation models
│   └── report.py             # SEOReport model
│
├── prompts/
│   ├── content_gap.txt       # Prompt: content gap analysis
│   ├── seo_evaluation.txt    # Prompt: SEO quality evaluation
│   └── recommendations.txt   # Prompt: actionable recommendations
│
├── config/
│   ├── __init__.py
│   ├── settings.py           # Pydantic Settings (env-based)
│   └── targets.yaml          # Crawl targets and competitor URLs
│
├── utils/
│   ├── __init__.py
│   ├── logger.py             # Structured logging
│   ├── retry.py              # Async retry with exponential backoff
│   └── token_counter.py      # Token usage tracking
│
├── tests/
│   ├── conftest.py
│   ├── test_crawler.py
│   ├── test_analyzer.py
│   ├── test_scorer.py
│   └── test_reporter.py
│
├── examples/
│   └── dubai_marina_report.md   # Sample output report
│
├── main.py                   # CLI entrypoint
├── pyproject.toml
├── .env.example
└── README.md
```

---

## 🚀 Quickstart

### 1. Clone & Install

```bash
git clone https://github.com/MrBoyard7/real-estate-seo-ai-agent.git
cd real-estate-seo-ai-agent

# Install with pip (requires Python 3.12+)
pip install -e ".[dev]"

# Install Playwright browsers
playwright install chromium
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env with your API key
```

```env
ANTHROPIC_API_KEY=sk-ant-...
TARGET_URL=https://yoursite.com/area-guides/dubai-marina
COMPETITOR_URL=https://www.bayut.com/area-guides/dubai-marina/
```

### 3. Run

```bash
# Single area guide analysis
python main.py --area "dubai-marina"

# Full batch analysis from targets.yaml
python main.py --batch

# Output format
python main.py --area "downtown-dubai" --format json
```

---

## 📊 Sample Output

Below is a truncated excerpt from a real analysis of a Dubai Marina area guide page.

```markdown
# SEO Analysis Report — Dubai Marina

## Executive Summary
Our Dubai Marina area guide scores 61/100 vs Bayut's 84/100.
The primary gaps are: missing transport section, no FAQ schema,
shallow content on schools and hospitals, and 14 missing internal links.

## SEO Scores

| Factor                | Our Page | Bayut  |
|-----------------------|----------|--------|
| Heading Structure     | 7/10     | 9/10   |
| Keyword Coverage      | 6/10     | 8/10   |
| Entity Coverage       | 5/10     | 9/10   |
| Topical Completeness  | 5/10     | 8/10   |
| Internal Linking      | 4/10     | 8/10   |
| Metadata Quality      | 7/10     | 8/10   |
| Schema Markup         | 3/10     | 8/10   |
| Image Optimization    | 6/10     | 7/10   |
| Content Depth         | 6/10     | 9/10   |
| Overall               | 61/100   | 84/100 |

## Top Recommendations (High Priority)

### 1. Add a Metro & Transport Section [HIGH — Est. +8pts]
Bayut has a full section on the Dubai Metro Red Line with station names,
bus routes, and proximity data. We have none. This is a major content gap
for search intent around "Dubai Marina transport" and "how to get to Dubai Marina".

### 2. Add FAQ Schema Markup [HIGH — Est. +6pts]
Bayut has 12 FAQ schema items targeting long-tail questions.
We have 0 structured FAQ content. Implement JSON-LD FAQ schema.

### 3. Expand Schools & Education Section [HIGH — Est. +5pts]
Missing: Emirates International School, Dubai British School, The Winchester School.
Add a table of nearby schools with distances and curriculum types.
```

---

## 🧠 LLM Prompt Design

All prompts are stored in `prompts/` and versioned. The content gap prompt instructs the model to return structured JSON, which is then parsed into Pydantic models for type-safe downstream processing.

```python
# analyzers/content_analyzer.py (excerpt)

class ContentAnalyzer:
    def __init__(self, settings: Settings):
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.model = "claude-3-5-sonnet-20241022"

    async def analyze_gap(
        self,
        our_content: ExtractedContent,
        competitor_content: ExtractedContent,
    ) -> ContentGapAnalysis:
        prompt = self._build_gap_prompt(our_content, competitor_content)
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )
        return ContentGapAnalysis.model_validate_json(response.content[0].text)
```

---

## ⚙️ SEO Scoring Model

The `SEOScorer` evaluates pages across 10 weighted factors:

| Factor | Weight |
|--------|--------|
| Content depth & topical completeness | 25% |
| Entity and semantic coverage | 20% |
| Internal linking | 15% |
| Heading structure | 10% |
| Keyword coverage | 10% |
| Schema markup | 8% |
| Metadata quality | 5% |
| Image optimization | 4% |
| Content freshness signals | 2% |
| Readability | 1% |

---

## 🧪 Running Tests

```bash
# Run full test suite with coverage
python -m pytest tests/ -v --cov=. --cov-report=term-missing
```

**Results:** 121 tests passing · 96% coverage · 0 failures

```bash
# Lint check
python -m ruff check .

# Type checking
python -m mypy agents/ analyzers/ crawlers/ models/ reporters/ config/ utils/ --ignore-missing-imports
```

Tests use `pytest-asyncio` for async node testing and `unittest.mock` for mocking all external calls (Playwright, Claude API, file I/O). No network access required to run the test suite.

---

## 🗺️ Roadmap

- [ ] Add support for Abu Dhabi competitor analysis (Dubizzle, etc.)
- [ ] Integrate SerpAPI for live SERP position tracking
- [ ] Add Google Search Console API connector for impression data
- [ ] Build a Streamlit dashboard for non-technical SEO teams
- [ ] Support multilingual analysis (Arabic area guide pages)
- [ ] Export to Google Docs via API

---

## 🤝 Contributing

Pull requests are welcome. For major changes, please open an issue first.

```bash
# Dev setup
pip install -e ".[dev]"
pre-commit install
```

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<p align="center">Built with 🧠 LangGraph · 🤖 Claude 3.5 Sonnet · 🎭 Playwright</p>