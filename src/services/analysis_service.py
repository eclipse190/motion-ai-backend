from __future__ import annotations

import logging

from .openai_service import maybe_generate_ai_summary
from ..analyzers.frame_extraction_analyzer import (
    analyze_with_frame_extraction,
    build_frame_processing_timeline_events,
    build_placeholder_team_summaries,
)
from ..analyzers.placeholder_analyzer import unsupported_analysis_mode_error
from ..config import get_settings
from ..models import AnalyzeMatchRequest, JobRecord, utc_now_iso
from ..storage import save_job, save_report


logger = logging.getLogger(__name__)


def _finalize_frame_extraction_report(report: dict, payload: AnalyzeMatchRequest) -> dict:
    extracted_frame_paths = report.pop("_extracted_frame_paths", None)

    report["team_summaries_are_placeholders"] = True
    report["team_summaries"] = build_placeholder_team_summaries(
        payload.red_alliance,
        payload.blue_alliance,
    )
    report["timeline_events_are_processing_markers"] = True
    report["timeline_events"] = build_frame_processing_timeline_events(extracted_frame_paths)
    report["vision_events_detected"] = False
    report["scoring_events_detected"] = False
    report["analysis_warning"] = (
        "Motion AI extracted frames and generated video processing markers. "
        "Team summaries are roster placeholders only. Robot detection and scoring "
        "detection are not implemented yet."
    )

    if not report.get("team_summaries"):
        report["team_summaries"] = build_placeholder_team_summaries(
            report["red_alliance"],
            report["blue_alliance"],
        )

    if not report.get("timeline_events"):
        report["timeline_events"] = build_frame_processing_timeline_events(extracted_frame_paths)

    return report


def run_analysis(payload: AnalyzeMatchRequest, tba_match_key: str | None = None) -> JobRecord:
    settings = get_settings()
    job = JobRecord(request=payload, status="processing", tba_match_key=tba_match_key)
    save_job(job)

    try:
        if settings.analysis_mode == "frame_extraction":
            report = analyze_with_frame_extraction(
                job.analysis_id,
                payload,
                job.created_at,
                tba_match_key=job.tba_match_key,
            )
            report = _finalize_frame_extraction_report(report, payload)
        else:
            raise ValueError(unsupported_analysis_mode_error(settings.analysis_mode))

        ai_summary, ai_model, ai_error = maybe_generate_ai_summary(report)
        report["ai_summary"] = ai_summary
        report["ai_summary_model"] = ai_model
        report["ai_summary_error"] = ai_error
        print(f"Saving report {job.analysis_id}")
        print(f"team_summaries count: {len(report['team_summaries'])}")
        print(f"timeline_events count: {len(report['timeline_events'])}")
        print(f"frames_extracted: {report.get('frames_extracted')}")
        logger.info(
            "Prepared report for analysis_id=%s frames_extracted=%s team_summaries=%s timeline_events=%s",
            job.analysis_id,
            report.get("frames_extracted"),
            len(report.get("team_summaries", [])),
            len(report.get("timeline_events", [])),
        )

        job.status = "complete"
        job.report = report
        job.completed_at = report["completed_at"]

        save_report(job.analysis_id, report)
        save_job(job)
        return job
    except Exception as exc:
        job.status = "failed"
        job.error_message = str(exc)
        job.completed_at = utc_now_iso()
        job.report = None
        save_job(job)
        return job
