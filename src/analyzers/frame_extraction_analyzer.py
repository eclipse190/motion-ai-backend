from __future__ import annotations

from ..models import AnalyzeMatchRequest, utc_now_iso
from ..scoring.rebuilt_2026_final import SCORING_RULES_VERSION
from ..services.video_service import download_youtube_video, extract_frames_at_1fps


def analyze_with_frame_extraction(
    analysis_id: str,
    payload: AnalyzeMatchRequest,
    created_at: str,
    tba_match_key: str | None = None,
) -> dict:
    video_path = download_youtube_video(analysis_id, str(payload.youtube_url))
    frames_extracted = extract_frames_at_1fps(analysis_id, video_path)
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
        "analysis_warning": "Motion AI extracted frames from the video, but robot detection and scoring detection are not implemented yet.",
        "team_summaries": [],
        "timeline_events": [],
        "ai_summary": None,
        "ai_summary_model": None,
        "ai_summary_error": None,
        "created_at": created_at,
        "completed_at": completed_at,
    }
