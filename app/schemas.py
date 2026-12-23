from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field, field_validator


class Prospect(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    linkedin_url: str | None = None
    phone: str | None = None
    title: str | None = None


class Signal(BaseModel):
    type: str
    detected_at: datetime
    context: dict[str, Any] = Field(default_factory=dict)

    @field_validator("type")
    @classmethod
    def normalize_type(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("context", mode="before")
    @classmethod
    def coerce_context(cls, v: Any) -> dict[str, Any]:
        if v is None:
            return {}
        if isinstance(v, str):
            import json

            try:
                parsed = json.loads(v)
                return parsed if isinstance(parsed, dict) else {"raw": v}
            except json.JSONDecodeError:
                return {"raw": v}
        return v


class Company(BaseModel):
    name: str
    domain: str | None = None
    industry: str | None = None
    employee_count: int | None = None


class ClayPayload(BaseModel):
    prospect: Prospect
    signal: Signal
    company: Company
    assigned_sdr: str | None = None


class EmailStep(BaseModel):
    subject: str
    body: str
    send_after_days: int | None = None


class GeneratedDraft(BaseModel):
    signal_summary: str
    email_sequence: list[EmailStep]
    call_hook: str
    linkedin_connection: str
    linkedin_inmail: str


class DraftResponse(BaseModel):
    draft_id: str
    generated: GeneratedDraft
