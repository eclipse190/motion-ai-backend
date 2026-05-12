from __future__ import annotations

from openai import OpenAI

from ..config import get_settings


def maybe_generate_ai_summary(report: dict) -> tuple[str | None, str | None, str | None]:
    settings = get_settings()
    if not settings.openai_api_key:
        return None, None, None

    try:
        client = OpenAI(api_key=settings.openai_api_key)
        prompt = (
            "Summarize this Motion AI analysis report in 2-3 short sentences without inventing "
            "robot detections, scoring events, or match outcomes. Be explicit that detection is "
            "not implemented when appropriate.\n\n"
            f"Report:\n{report}"
        )
        response = client.responses.create(
            model=settings.openai_model,
            input=prompt,
        )
        return response.output_text, settings.openai_model, None
    except Exception as exc:
        return None, settings.openai_model, str(exc)
