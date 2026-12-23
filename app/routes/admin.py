"""Admin endpoints — for triggering the approve/edit/ignore actions manually.

Used before Slack is wired up. Once Slack is approved and the /slack-events
endpoint is live, these admin endpoints will still be useful for retries and
backfills.
"""

import json
import logging
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app import db, gong
from app.config import settings
from app.schemas import Company, GeneratedDraft, Prospect

log = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])


class ApproveRequest(BaseModel):
    owner_email: str | None = None  # defaults to draft's assigned_sdr or settings.default_sdr_email
    flow_id: str | None = None  # defaults to settings.gong_flow_id


class IgnoreRequest(BaseModel):
    reason: str = ""


def _load_draft(draft_id: UUID) -> dict:
    with db.get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT id::text, prospect, signal, company, generated, assigned_sdr, outcome "
            "FROM drafts WHERE id = %s::uuid",
            (str(draft_id),),
        )
        row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="draft not found")
    return row


def _parse_jsonb(value) -> dict:
    """JSONB columns come back as already-parsed dicts in psycopg 3 — but
    handle the string case for safety."""
    if isinstance(value, str):
        return json.loads(value)
    return value


@router.post("/drafts/{draft_id}/approve")
def approve(draft_id: UUID, body: ApproveRequest | None = None) -> dict:
    row = _load_draft(draft_id)
    if row["outcome"]:
        raise HTTPException(status_code=409, detail=f"draft already {row['outcome']}")

    prospect = Prospect(**_parse_jsonb(row["prospect"]))
    company = Company(**_parse_jsonb(row["company"]))
    generated = GeneratedDraft(**_parse_jsonb(row["generated"]))

    owner_email = (
        (body.owner_email if body else None)
        or row["assigned_sdr"]
        or settings.default_sdr_email
    )
    if not owner_email:
        raise HTTPException(
            status_code=400,
            detail=(
                "no owner_email available "
                "(draft has no assigned_sdr and DEFAULT_SDR_EMAIL is unset)"
            ),
        )

    try:
        result = gong.enroll_prospect(
            prospect=prospect,
            company=company,
            generated=generated,
            owner_email=owner_email,
            flow_id=body.flow_id if body else None,
        )
    except gong.GongError as e:
        log.exception("gong enrollment failed for draft %s", draft_id)
        raise HTTPException(status_code=502, detail=f"gong error: {e}") from e

    db.update_draft(
        str(draft_id),
        outcome="approved",
        gong_prospect_id=result["prospect_id"],
    )
    db.insert_feedback(
        draft_id=str(draft_id),
        signal_type=_parse_jsonb(row["signal"])["type"],
        outcome="approved",
        original_text=json.dumps(generated.model_dump()["email_sequence"]),
    )
    return {"status": "approved", **result}


@router.post("/drafts/{draft_id}/edit")
def edit(draft_id: UUID) -> dict:
    """Push prospect to Gong as a draft (no flow assignment) for manual SDR polish."""
    row = _load_draft(draft_id)
    if row["outcome"]:
        raise HTTPException(status_code=409, detail=f"draft already {row['outcome']}")

    prospect = Prospect(**_parse_jsonb(row["prospect"]))
    company = Company(**_parse_jsonb(row["company"]))

    try:
        prospect_id = gong.create_draft_only(prospect, company)
    except gong.GongError as e:
        log.exception("gong create_draft_only failed for draft %s", draft_id)
        raise HTTPException(status_code=502, detail=f"gong error: {e}") from e

    db.update_draft(str(draft_id), outcome="edited", gong_prospect_id=prospect_id)
    db.insert_feedback(
        draft_id=str(draft_id),
        signal_type=_parse_jsonb(row["signal"])["type"],
        outcome="edited",
        notes="pushed to Gong as draft for SDR polish",
    )
    return {"status": "edited", "prospect_id": prospect_id}


@router.post("/drafts/{draft_id}/ignore")
def ignore(draft_id: UUID, body: IgnoreRequest) -> dict:
    row = _load_draft(draft_id)
    if row["outcome"]:
        raise HTTPException(status_code=409, detail=f"draft already {row['outcome']}")

    reason = body.reason or "no_reason_given"
    db.update_draft(str(draft_id), outcome="ignored", ignore_reason=reason)
    db.insert_feedback(
        draft_id=str(draft_id),
        signal_type=_parse_jsonb(row["signal"])["type"],
        outcome="ignored",
        ignore_reason=reason,
    )
    return {"status": "ignored", "reason": reason}
