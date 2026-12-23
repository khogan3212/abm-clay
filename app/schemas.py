import hashlib
import json
import math
import re
from datetime import UTC, datetime
from typing import Annotated, Any

from pydantic import (
    BaseModel,
    BeforeValidator,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

EMAIL_COUNT = 4
LINKEDIN_NOTE_MAX = 280

NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def _optional_text(v: Any) -> Any:
    """Clay sends an empty column as "" and an all-digit one as a number."""
    if isinstance(v, int | float):
        v = str(v)
    return (v.strip() or None) if isinstance(v, str) else v


OptionalText = Annotated[str | None, BeforeValidator(_optional_text)]


def clean(value: Any) -> Any:
    """Drop what JSON allows and Postgres cannot store: NUL, broken surrogates, NaN and infinity."""
    if isinstance(value, str):
        return re.sub("[\x00\ud800-\udfff]", "", value)
    if isinstance(value, dict):
        return {clean(k): clean(v) for k, v in value.items()}
    if isinstance(value, list):
        return [clean(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


class CleanModel(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def clean_input(cls, data: Any) -> Any:
        return clean(data)


class Prospect(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    linkedin_url: OptionalText = None
    phone: OptionalText = None
    title: OptionalText = None
    crm_id: OptionalText = None  # CRM contact or lead ID. Gong needs it to enroll someone.


class Signal(BaseModel):
    type: str
    detected_at: datetime
    event_id: OptionalText = None  # the sender's own ID for the event, if it has one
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
            try:
                parsed = json.loads(v)
                return clean(parsed) if isinstance(parsed, dict) else {"raw": v}
            except json.JSONDecodeError:
                return {"raw": v}
        return v


class Company(BaseModel):
    name: str
    domain: OptionalText = None
    industry: OptionalText = None
    employee_count: int | str | None = None  # a number, or a range such as "51-200"

    @field_validator("employee_count", mode="before")
    @classmethod
    def read_employee_count(cls, v: Any) -> int | str | None:
        """It is only context for the prompt, so an odd value is dropped and never refused."""
        text = str(v).strip()
        if re.fullmatch(r"\d{1,3}(,\d{3})+|\d+(\.0+)?", text):
            return int(text.replace(",", "").split(".")[0])
        return text if isinstance(v, str) and re.search(r"\d", text) else None


class ClayPayload(CleanModel):
    prospect: Prospect
    signal: Signal
    company: Company
    assigned_sdr: OptionalText = None

    def idempotency_key(self) -> str:
        """The same person, signal type and event is the same signal. The event is event_id, or
        else detected_at. The context is left out: values like posted_days_ago change daily."""
        at = self.signal.detected_at
        at = at.replace(tzinfo=UTC) if at.tzinfo is None else at.astimezone(UTC)
        event = ["id", self.signal.event_id] if self.signal.event_id else ["at", at.isoformat()]
        parts = [self.prospect.email.lower(), self.signal.type, *event]
        return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


class EmailStep(BaseModel):
    subject: NonBlank
    body: NonBlank
    send_after_days: int | None = None  # advice for the reviewer: Gong uses the flow's own delays


class GeneratedDraft(CleanModel):
    signal_summary: str
    email_sequence: list[EmailStep] = Field(min_length=EMAIL_COUNT, max_length=EMAIL_COUNT)
    call_hook: str
    linkedin_connection: str = Field(max_length=LINKEDIN_NOTE_MAX)
    linkedin_inmail: str


class DraftResponse(BaseModel):
    draft_id: str
    version: int  # send it back with /edit and /approve
    generated: GeneratedDraft
    duplicate: bool = False  # true when this signal already had a draft
