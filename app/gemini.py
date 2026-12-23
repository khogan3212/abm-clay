"""Gemini client. Single function: generate_draft(payload) -> GeneratedDraft."""

import json
from typing import Any

import httpx
from pydantic import ValidationError

from app.config import settings
from app.schemas import EMAIL_COUNT, ClayPayload, GeneratedDraft
from app.signals import get_signal_context

GEMINI_URL_TEMPLATE = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)

SYSTEM_INSTRUCTION = """\
You are an expert SDR copywriter at Northwind. Convert a single intent signal about a \
prospect into a short, multi-channel outreach plan that a human SDR will review before sending.

Hard rules:
- Be specific to the signal. The opener must reference something the prospect would recognize as \
unique to them, never a generic line that could apply to any company.
- Be brief. Email bodies under 90 words. LinkedIn connection note under 280 characters. InMail \
under 150 words. Call hook under 40 words.
- No hype words ("revolutionary", "game-changer", "synergy", "leverage"). No emoji. No exclamation \
points except in greetings.
- Never invent facts. If a field is missing from the payload, write around it. Do not fabricate \
numbers, dates, or quotes.
- Write exactly 4 emails. The first is the hyper-personalized opener. Emails 2-4 are progressively \
shorter follow-ups that add a single new angle (proof point, peer reference, soft breakup).
- Follow any SIGNAL-SPECIFIC GUIDANCE in the user message.
- Output strictly valid JSON matching the response schema. No prose outside the JSON.
"""

RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "signal_summary",
        "email_sequence",
        "call_hook",
        "linkedin_connection",
        "linkedin_inmail",
    ],
    "properties": {
        "signal_summary": {"type": "string"},
        "email_sequence": {
            "type": "array",
            "minItems": EMAIL_COUNT,
            "maxItems": EMAIL_COUNT,
            "items": {
                "type": "object",
                "required": ["subject", "body"],
                "properties": {
                    "subject": {"type": "string"},
                    "body": {"type": "string"},
                    "send_after_days": {"type": "integer", "minimum": 0},
                },
            },
        },
        "call_hook": {"type": "string"},
        "linkedin_connection": {"type": "string"},
        "linkedin_inmail": {"type": "string"},
    },
}


def _build_user_prompt(payload: ClayPayload) -> str:
    guidance = get_signal_context(payload.signal.type)
    guidance_block = (
        f"SIGNAL-SPECIFIC GUIDANCE:\n{guidance}\n\n---\n\n" if guidance else ""
    )
    p = payload.prospect
    c = payload.company
    s = payload.signal
    return (
        f"{guidance_block}"
        f"SIGNAL TYPE: {s.type}\n"
        f"SIGNAL DETECTED: {s.detected_at.isoformat()}\n"
        f"SIGNAL CONTEXT: {json.dumps(s.context)}\n\n"
        f"PROSPECT:\n"
        f"- Name: {p.first_name} {p.last_name}\n"
        f"- Title: {p.title or 'unknown'}\n"
        f"- Email: {p.email}\n"
        f"- LinkedIn: {p.linkedin_url or 'unknown'}\n\n"
        f"COMPANY:\n"
        f"- Name: {c.name}\n"
        f"- Domain: {c.domain or 'unknown'}\n"
        f"- Industry: {c.industry or 'unknown'}\n"
        f"- Employee count: {c.employee_count or 'unknown'}\n\n"
        f"Produce a JSON object matching the response schema. "
        f"signal_summary is a 2-sentence brief for the SDR."
    )


def generate_draft(payload: ClayPayload) -> GeneratedDraft:
    """A draft that passes the schema. A reply that breaks it gets one more try."""
    try:
        return _ask(payload)
    except ValidationError:
        return _ask(payload)


def _ask(payload: ClayPayload) -> GeneratedDraft:
    url = GEMINI_URL_TEMPLATE.format(model=settings.gemini_model)
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
        "contents": [{"role": "user", "parts": [{"text": _build_user_prompt(payload)}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.7,
            "responseSchema": RESPONSE_SCHEMA,
        },
    }
    with httpx.Client(timeout=60.0) as client:
        resp = client.post(url, headers={"x-goog-api-key": settings.gemini_api_key}, json=body)
        resp.raise_for_status()
        data = resp.json()

    try:
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError) as e:
        raise RuntimeError(f"Gemini returned unexpected shape: {data}") from e

    return GeneratedDraft.model_validate_json(text)
