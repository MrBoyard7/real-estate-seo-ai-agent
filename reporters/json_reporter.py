"""
reporters/json_reporter.py
--------------------------
Writes the SEOReport to a structured JSON file.
"""

from __future__ import annotations

import json
from pathlib import Path

import structlog

from config.settings import Settings
from models.report import SEOReport

logger = structlog.get_logger(__name__)


class JSONReporter:
    """Serializes and writes the SEOReport to JSON."""

    def __init__(self, settings: Settings) -> None:
        self.output_dir = Path(settings.output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def write(self, report: SEOReport) -> Path:
        filename = (
            f"{report.area_name.lower().replace(' ', '-')}-seo-report-{report.report_id}.json"
        )
        path = self.output_dir / filename

        data = report.model_dump(
            mode="json",
            exclude={"our_content": {"raw_html"}, "competitor_content": {"raw_html"}},
        )

        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        logger.info("json_reporter.written", path=str(path))
        return path
