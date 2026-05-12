from __future__ import annotations

from .openai_service import maybe_generate_ai_summary
from ..analyzers.frame_extraction_analyzer import analyze_with_frame_extraction
from ..analyzers.placeholder_analyzer import unsupported_analysis_mode_error
from ..config import get_settings
from ..models import AnalyzeMatchRequest, JobRecord, utc_now_iso
from ..storage import save_job, save_report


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
        else:
            raise ValueError(unsupported_analysis_mode_error(settings.analysis_mode))

        ai_summary, ai_model, ai_error = maybe_generate_ai_summary(report)
        report["ai_summary"] = ai_summary
        report["ai_summary_model"] = ai_model
        report["ai_summary_error"] = ai_error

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
        raise
