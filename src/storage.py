from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from .config import get_settings
from .models import JobRecord


logger = logging.getLogger(__name__)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def get_job_path(analysis_id: str) -> Path:
    return get_settings().jobs_dir / f"{analysis_id}.json"


def get_report_path(analysis_id: str) -> Path:
    return get_settings().reports_dir / f"{analysis_id}.json"


def save_job(job: JobRecord) -> None:
    _write_json(get_job_path(job.analysis_id), job.model_dump(mode="json"))


def load_job(analysis_id: str) -> JobRecord | None:
    job_path = get_job_path(analysis_id)
    if not job_path.exists():
        return None
    return JobRecord.model_validate(_read_json(job_path))


def save_report(analysis_id: str, report: dict[str, Any]) -> None:
    _write_json(get_report_path(analysis_id), report)
    logger.info(
        "Saved report for analysis_id=%s with frames_extracted=%s team_summaries=%s timeline_events=%s",
        analysis_id,
        report.get("frames_extracted"),
        len(report.get("team_summaries", [])),
        len(report.get("timeline_events", [])),
    )


def load_report(analysis_id: str) -> dict[str, Any] | None:
    report_path = get_report_path(analysis_id)
    if not report_path.exists():
        return None
    return _read_json(report_path)


def list_reports() -> list[dict[str, Any]]:
    reports_dir = get_settings().reports_dir
    reports: list[dict[str, Any]] = []
    for report_path in sorted(reports_dir.glob("*.json"), reverse=True):
        reports.append(_read_json(report_path))
    return reports
