from __future__ import annotations

import logging

from ..models import AnalyzeMatchRequest, utc_now_iso
from ..scoring.rebuilt_2026_final import SCORING_RULES_VERSION
from ..services.video_service import download_youtube_video, extract_frames_at_1fps


logger = logging.getLogger(__name__)


def _determine_phase(timestamp: int) -> str:
    if 0 <= timestamp < 15:
        return "auto"
    if 15 <= timestamp < 135:
        return "teleop"
    return "endgame"


def get_phase(timestamp: float) -> str:
    if timestamp < 15:
        return "auto"
    if timestamp < 135:
        return "teleop"
    return "endgame"


def build_frame_processing_timeline_events(frame_paths: list[str] | None = None) -> list[dict]:
    timeline_events: list[dict] = []
    frame_paths = frame_paths or []
    timestamps = list(range(0, 151, 15))

    for index, timestamp in enumerate(timestamps):
        evidence_frame = None
        if frame_paths:
            evidence_frame = frame_paths[min(index, len(frame_paths) - 1)]

        timeline_events.append(
            {
                "timestamp": timestamp,
                "phase": get_phase(timestamp),
                "team_number": None,
                "alliance": "unknown",
                "event_type": "frame_sample_processed",
                "points": 0,
                "confidence": 1.0,
                "description": "Motion AI processed a sampled frame from the match video.",
                "evidence_frame": evidence_frame,
            }
        )

    return timeline_events


def build_placeholder_team_summaries(red_alliance: list[int], blue_alliance: list[int]) -> list[dict]:
    team_summaries: list[dict] = []

    for alliance, teams in (("red", red_alliance), ("blue", blue_alliance)):
        for team_number in teams:
            team_summaries.append(
                {
                    "team_number": team_number,
                    "alliance": alliance,
                    "estimated_individual_points": 0,
                    "auto_points": 0,
                    "teleop_points": 0,
                    "endgame_points": 0,
                    "fuel_scored": 0,
                    "obstacles_crossed": 0,
                    "tower_level": "not_detected",
                    "scoring_attempts": 0,
                    "successful_scores": 0,
                    "confidence_score": 0.0,
                    "notes": "Team was listed in the alliance from TBA/manual input. Robot-specific scoring has not been detected yet.",
                }
            )

    return team_summaries


def analyze_with_frame_extraction(
    analysis_id: str,
    payload: AnalyzeMatchRequest,
    created_at: str,
    tba_match_key: str | None = None,
) -> dict:
    video_path = download_youtube_video(analysis_id, str(payload.youtube_url))
    sampled_frames = extract_frames_at_1fps(analysis_id, video_path)
    frames_extracted = len(sampled_frames)
    completed_at = utc_now_iso()

    return {
        "analysis_id": analysis_id,
        "tba_match_key": tba_match_key,
        "analysis_mode": "frame_extraction",
        "real_video_analysis": True,
        "event_name": payload.event_name,
        "match_number": payload.match_number,
        "youtube_url": str(payload.youtube_url),
        "game_year": payload.game_year,
        "game_name": payload.game_name,
        "scoring_rules_version": SCORING_RULES_VERSION,
        "red_alliance": payload.red_alliance,
        "blue_alliance": payload.blue_alliance,
        "frames_extracted": frames_extracted,
        "frame_sample_rate_fps": 1,
        "vision_events_detected": False,
        "scoring_events_detected": False,
        "individual_points_are_estimated": True,
        "score_disclaimer": "Motion AI estimates individual robot point contribution from video. These are not official FMS scores.",
        "analysis_warning": "Motion AI extracted frames and generated video processing markers. Team summaries are roster placeholders only. Robot detection and scoring detection are not implemented yet.",
        "team_summaries_are_placeholders": True,
        "team_summaries": [],
        "timeline_events_are_processing_markers": True,
        "timeline_events": [],
        "ai_summary": None,
        "ai_summary_model": None,
        "ai_summary_error": None,
        "created_at": created_at,
        "completed_at": completed_at,
        "_extracted_frame_paths": [
            str(frame_sample["evidence_frame"])
            for frame_sample in sampled_frames
            if frame_sample.get("evidence_frame")
        ],
    }
