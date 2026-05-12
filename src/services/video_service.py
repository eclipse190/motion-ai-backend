from __future__ import annotations

import subprocess
from pathlib import Path

import cv2

from ..config import BASE_DIR, get_settings


def download_youtube_video(analysis_id: str, youtube_url: str) -> Path:
    settings = get_settings()
    output_template = settings.videos_dir / f"{analysis_id}.%(ext)s"

    command = [
        "yt-dlp",
        "--no-playlist",
        "--format",
        "mp4/best",
        "--output",
        str(output_template),
        youtube_url,
    ]

    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        error_output = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"Video download failed: {error_output}")

    video_candidates = sorted(settings.videos_dir.glob(f"{analysis_id}.*"))
    if not video_candidates:
        raise RuntimeError("Video download failed: no output file was created")

    return video_candidates[0]


def extract_frames_at_1fps(analysis_id: str, video_path: Path) -> list[dict[str, int | str]]:
    settings = get_settings()
    frames_dir = settings.frames_dir / analysis_id
    frames_dir.mkdir(parents=True, exist_ok=True)

    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise RuntimeError("Frame extraction failed: unable to open downloaded video")

    source_fps = capture.get(cv2.CAP_PROP_FPS)
    if not source_fps or source_fps <= 0:
        capture.release()
        raise RuntimeError("Frame extraction failed: video FPS could not be determined")

    frame_interval = max(int(round(source_fps)), 1)
    frame_index = 0
    sampled_frames: list[dict[str, int | str]] = []

    while True:
        ok, frame = capture.read()
        if not ok:
            break

        if frame_index % frame_interval == 0:
            sample_timestamp = int(round(frame_index / source_fps))
            output_path = frames_dir / f"frame_{len(sampled_frames):05d}.jpg"
            write_ok = cv2.imwrite(str(output_path), frame)
            if not write_ok:
                capture.release()
                raise RuntimeError(f"Frame extraction failed: could not write {output_path.name}")
            sampled_frames.append(
                {
                    "timestamp": sample_timestamp,
                    "evidence_frame": str(output_path.relative_to(BASE_DIR)).replace("\\", "/"),
                }
            )

        frame_index += 1

    capture.release()
    return sampled_frames
