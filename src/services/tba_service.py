from __future__ import annotations

from typing import Any

import requests
from fastapi import HTTPException

from ..config import get_settings

TBA_API_BASE_URL = "https://www.thebluealliance.com/api/v3"


def is_tba_configured() -> bool:
    settings = get_settings()
    return bool(settings.tba_api_key)


def _get_tba_headers() -> dict[str, str]:
    settings = get_settings()
    if not settings.tba_api_key:
        raise HTTPException(status_code=503, detail="TBA_API_KEY is not configured on the backend")
    return {"X-TBA-Auth-Key": settings.tba_api_key}


def _get_tba_json(path: str) -> dict[str, Any]:
    url = f"{TBA_API_BASE_URL}{path}"
    try:
        response = requests.get(url, headers=_get_tba_headers(), timeout=20)
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"TBA request failed: {exc}") from exc

    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="TBA resource not found")
    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"TBA request failed with status {response.status_code}",
        )

    return response.json()


def get_match(match_key: str) -> dict[str, Any]:
    return _get_tba_json(f"/match/{match_key}")


def get_event(event_key: str) -> dict[str, Any]:
    return _get_tba_json(f"/event/{event_key}")


def extract_team_number(team_key: str) -> int:
    if not team_key.startswith("frc"):
        raise ValueError(f"Unexpected team key format: {team_key}")
    return int(team_key.removeprefix("frc"))


def _build_match_number(comp_level: str, set_number: int, match_number: int) -> str:
    if comp_level == "qm":
        return f"qm{match_number}"
    if comp_level in {"ef", "qf", "sf", "f"}:
        return f"{comp_level}{set_number}m{match_number}"
    return f"{comp_level}{set_number}m{match_number}"


def _extract_youtube_url(match_data: dict[str, Any]) -> str:
    videos = match_data.get("videos") or []
    for video in videos:
        if video.get("type") == "youtube" and video.get("key"):
            return f"https://www.youtube.com/watch?v={video['key']}"
    return ""


def build_match_metadata_from_tba(match_key: str) -> dict[str, Any]:
    match_data = get_match(match_key)
    event_key = match_data.get("event_key")
    if not event_key:
        raise HTTPException(status_code=502, detail="TBA match response did not include event_key")

    event_data = get_event(event_key)
    alliances = match_data.get("alliances") or {}
    red = alliances.get("red") or {}
    blue = alliances.get("blue") or {}

    try:
        red_alliance = [extract_team_number(team_key) for team_key in red.get("team_keys", [])]
        blue_alliance = [extract_team_number(team_key) for team_key in blue.get("team_keys", [])]
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {
        "tba_match_key": match_key,
        "event_name": event_data.get("name", ""),
        "event_key": event_key,
        "match_number": _build_match_number(
            comp_level=match_data.get("comp_level", ""),
            set_number=match_data.get("set_number", 1),
            match_number=match_data.get("match_number", 0),
        ),
        "youtube_url": _extract_youtube_url(match_data),
        "game_year": event_data.get("year", 2026),
        "game_name": "REBUILT",
        "red_alliance": red_alliance,
        "blue_alliance": blue_alliance,
    }
