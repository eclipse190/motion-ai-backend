from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import BASE_DIR, ensure_data_directories, get_settings
from .models import (
    AnalysisStatusResponse,
    AnalyzeMatchRequest,
    AnalyzeMatchResponse,
    AnalyzeTbaMatchRequest,
    AnalyzeTbaMatchResponse,
    PingResponse,
    RootResponse,
    RouteInfo,
)
from .services.analysis_service import run_analysis
from .services.tba_service import build_match_metadata_from_tba
from .storage import get_job_path, get_report_path, list_reports, load_job, load_report


settings = get_settings()

app = FastAPI(title="Motion AI Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.on_event("startup")
def create_storage_directories() -> None:
    ensure_data_directories(settings)


@app.get("/", response_model=RootResponse)
def root() -> RootResponse:
    return RootResponse(client_dev_mode=settings.allow_client_dev_mode)


@app.get("/debug/ping", response_model=PingResponse)
def debug_ping() -> PingResponse:
    return PingResponse()


@app.get("/debug/routes", response_model=list[RouteInfo])
def debug_routes() -> list[RouteInfo]:
    route_items: list[RouteInfo] = []
    for route in app.routes:
        methods = sorted(list(route.methods or []))
        route_items.append(RouteInfo(path=route.path, name=route.name, methods=methods))
    return route_items


@app.get("/debug/report/{analysis_id}")
def debug_report(analysis_id: str) -> dict:
    job_path = get_job_path(analysis_id)
    report_path = get_report_path(analysis_id)
    job = load_job(analysis_id)
    report = load_report(analysis_id)

    return {
        "analysis_id": analysis_id,
        "job_exists": job is not None,
        "report_exists": report is not None,
        "job_path": str(job_path.relative_to(BASE_DIR)),
        "report_path": str(report_path.relative_to(BASE_DIR)),
        "job": job.model_dump(mode="json") if job is not None else None,
        "report": report,
    }


@app.get("/debug/report-summary/{analysis_id}")
def debug_report_summary(analysis_id: str) -> dict:
    report = load_report(analysis_id)
    if report is None:
        return {
            "analysis_id": analysis_id,
            "report_exists": False,
            "team_summaries_count": 0,
            "timeline_events_count": 0,
            "frames_extracted": None,
            "first_team_summary": None,
            "first_timeline_event": None,
        }

    team_summaries = report.get("team_summaries") or []
    timeline_events = report.get("timeline_events") or []
    return {
        "analysis_id": analysis_id,
        "report_exists": True,
        "team_summaries_count": len(team_summaries),
        "timeline_events_count": len(timeline_events),
        "frames_extracted": report.get("frames_extracted"),
        "first_team_summary": team_summaries[0] if team_summaries else None,
        "first_timeline_event": timeline_events[0] if timeline_events else None,
    }


@app.post("/analyze-match", response_model=AnalyzeMatchResponse)
def analyze_match(payload: AnalyzeMatchRequest) -> AnalyzeMatchResponse:
    job = run_analysis(payload)
    return AnalyzeMatchResponse(
        analysis_id=job.analysis_id,
        status=job.status,
        error_message=job.error_message,
        report=job.report,
    )


@app.post("/analyze-tba-match", response_model=AnalyzeTbaMatchResponse)
def analyze_tba_match(payload: AnalyzeTbaMatchRequest) -> AnalyzeTbaMatchResponse:
    metadata = build_match_metadata_from_tba(payload.tba_match_key)

    youtube_url = metadata.get("youtube_url", "")
    if payload.youtube_url_override and payload.youtube_url_override.strip():
        youtube_url = payload.youtube_url_override.strip()

    if not youtube_url:
        raise HTTPException(
            status_code=400,
            detail="No YouTube video found for this TBA match. Please provide a YouTube URL override.",
        )

    analysis_request = AnalyzeMatchRequest.model_validate(
        {
            "event_name": metadata["event_name"],
            "match_number": metadata["match_number"],
            "youtube_url": youtube_url,
            "game_year": metadata["game_year"],
            "game_name": metadata["game_name"],
            "red_alliance": metadata["red_alliance"],
            "blue_alliance": metadata["blue_alliance"],
        }
    )

    job = run_analysis(analysis_request, tba_match_key=payload.tba_match_key)
    return AnalyzeTbaMatchResponse(
        analysis_id=job.analysis_id,
        status=job.status,
        tba_match_key=payload.tba_match_key,
        error_message=job.error_message,
        report=job.report,
    )


@app.get("/analysis/{analysis_id}", response_model=AnalysisStatusResponse)
def get_analysis(analysis_id: str) -> AnalysisStatusResponse:
    job = load_job(analysis_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Analysis not found")

    return AnalysisStatusResponse(
        analysis_id=job.analysis_id,
        status=job.status,
        error_message=job.error_message,
        report=job.report,
        created_at=job.created_at,
        completed_at=job.completed_at,
    )


@app.get("/tba/match/{match_key}")
def get_tba_match_metadata(match_key: str) -> dict:
    return build_match_metadata_from_tba(match_key)


@app.get("/reports")
def get_reports() -> list[dict]:
    return list_reports()


@app.get("/reports/{analysis_id}")
def get_report(analysis_id: str) -> dict:
    report = load_report(analysis_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return report
