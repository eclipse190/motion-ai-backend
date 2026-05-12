from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field, HttpUrl


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class AnalyzeMatchRequest(BaseModel):
    event_name: str
    match_number: str
    youtube_url: HttpUrl
    game_year: int = 2026
    game_name: str = "REBUILT"
    red_alliance: list[int]
    blue_alliance: list[int]


class AnalyzeMatchResponse(BaseModel):
    analysis_id: str
    status: Literal["complete", "failed"]
    error_message: str | None = None
    report: dict[str, Any] | None = None


class AnalyzeTbaMatchRequest(BaseModel):
    tba_match_key: str
    youtube_url_override: str | None = None


class AnalyzeTbaMatchResponse(BaseModel):
    analysis_id: str
    status: Literal["complete", "failed"]
    tba_match_key: str
    error_message: str | None = None
    report: dict[str, Any] | None = None


class JobRecord(BaseModel):
    analysis_id: str = Field(default_factory=lambda: str(uuid4()))
    status: Literal["pending", "processing", "complete", "failed"] = "pending"
    error_message: str | None = None
    request: AnalyzeMatchRequest
    tba_match_key: str | None = None
    report: dict[str, Any] | None = None
    created_at: str = Field(default_factory=utc_now_iso)
    completed_at: str | None = None


class RootResponse(BaseModel):
    name: str = "Motion AI Backend"
    status: str = "ok"
    client_dev_mode: bool


class PingResponse(BaseModel):
    ok: bool = True
    message: str = "Motion AI backend is reachable"


class RouteInfo(BaseModel):
    path: str
    name: str
    methods: list[str]


class AnalysisStatusResponse(BaseModel):
    analysis_id: str
    status: Literal["pending", "processing", "complete", "failed"]
    error_message: str | None = None
    report: dict[str, Any] | None = None
    created_at: str
    completed_at: str | None = None
