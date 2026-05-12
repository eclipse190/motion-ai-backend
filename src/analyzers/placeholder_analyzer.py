from __future__ import annotations


def unsupported_analysis_mode_error(analysis_mode: str) -> str:
    return (
        f"Unsupported ANALYSIS_MODE '{analysis_mode}'. "
        "Currently only 'frame_extraction' is implemented."
    )
