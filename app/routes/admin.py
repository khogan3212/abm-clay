"""Admin endpoints: read, edit, approve, ignore and resolve drafts.

This is the whole review step today. Slack buttons would call the same functions.
"""

import json
import logging
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ValidationError

from app import db, gong
from app.config import settings
from app.schemas import CleanModel, EmailStep, GeneratedDraft, NonBlank, OptionalText

log = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])


class ApproveRequest(CleanModel):
    version: int  # the version the reviewer read
    owner_email: OptionalText = None  # defaults to assigned_sdr, then DEFAULT_SDR_EMAIL
    flow_id: OptionalText = None  # defaults to settings.gong_flow_id


class EditRequest(CleanModel):
    """Only the fields that are sent change. email_sequence replaces all four emails."""

    version: int  # the version the edit is based on
    signal_summary: str | None = None
    email_sequence: list[EmailStep] | None = None
    call_hook: str | None = None
    linkedin_connection: str | None = None
    linkedin_inmail: str | None = None
    crm_id: NonBlank | None = None


class IgnoreRequest(CleanModel):
    reason: str = ""


class ResolveRequest(BaseModel):
    enrolled: bool  # what a person saw in Gong


def _load_draft(draft_id: UUID) -> dict:
    row = db.get_draft(str(draft_id))
    if not row:
        raise HTTPException(status_code=404, detail="draft not found")
    return row


def _load_waiting(draft_id: UUID, version: int | None = None) -> dict:
    row = _load_draft(draft_id)
    if row["outcome"] or version not in (None, row["version"]):
        raise _not_waiting(row)
    return row


def _not_waiting(row: dict) -> HTTPException:
    detail = f"draft is not waiting for review: {row['outcome']}"
    if not row["outcome"]:
        detail = f"the draft has changed: it is now version {row['version']}. Read it again first"
    if row["outcome"] == "check_gong":
        detail += f". {row['last_error']}. Look for the prospect in Gong, then call /resolve"
    return HTTPException(status_code=409, detail=detail)


def _parse(generated: dict) -> GeneratedDraft:
    try:
        return GeneratedDraft(**generated)
    except ValidationError as e:
        problems = "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())
        raise HTTPException(status_code=422, detail=f"draft breaks the rules: {problems}") from e


def _emails(generated: dict) -> str:
    return json.dumps(generated["email_sequence"])


@router.get("/drafts/{draft_id}")
def read(draft_id: UUID) -> dict:
    return _load_draft(draft_id)


@router.post("/drafts/{draft_id}/approve")
def approve(draft_id: UUID, body: ApproveRequest) -> dict:
    """Enroll the prospect in Gong with this draft's copy. At most one request gets that far."""
    row = _load_waiting(draft_id, body.version)

    owner_email = body.owner_email or row["assigned_sdr"] or settings.default_sdr_email
    flow_id = body.flow_id or settings.gong_flow_id
    crm_id = row["prospect"].get("crm_id")
    missing = gong.missing_settings()
    if not owner_email:
        missing.append("owner_email (or assigned_sdr, or DEFAULT_SDR_EMAIL)")
    if not flow_id:
        missing.append("flow_id (or GONG_FLOW_ID)")
    if not crm_id:
        missing.append("prospect.crm_id (add it with /edit)")
    if missing:
        raise HTTPException(status_code=400, detail=f"cannot approve without {', '.join(missing)}")
    _parse(row["generated"])

    claimed = db.claim_draft(str(draft_id), body.version)
    if not claimed:
        raise _not_waiting(_load_draft(draft_id))

    where = f"flow {flow_id}, CRM ID {claimed['prospect'].get('crm_id')}"
    try:
        generated = GeneratedDraft(**claimed["generated"])
        result = gong.enroll_prospect(
            claimed["prospect"]["crm_id"], generated, owner_email, flow_id
        )
    except gong.GongError as e:
        log.exception("gong did not enroll draft %s", draft_id)
        db.release_draft(str(draft_id), str(e))
        raise HTTPException(status_code=502, detail=f"not enrolled: {e}") from e
    except Exception as e:
        log.exception("unknown gong outcome for draft %s", draft_id)
        db.flag_draft(str(draft_id), f"{e} ({where})")
        raise HTTPException(
            status_code=502,
            detail=f"unknown whether Gong enrolled the prospect: {e} ({where}). "
            "Look in Gong, then call /resolve",
        ) from e

    # If this write fails, the draft stays "approving" and /resolve can finish it later.
    saved = db.finish_approval(
        str(draft_id),
        flow_instance_id=result["flow_instance_id"],
        feedback={
            "signal_type": claimed["signal"]["type"],
            "outcome": "approved",
            "final_sent_text": _emails(claimed["generated"]),
        },
    )
    if not saved:
        log.error("draft %s was enrolled in Gong but was no longer claimed", draft_id)
    return {"status": "approved", **result}


@router.post("/drafts/{draft_id}/edit")
def edit(draft_id: UUID, body: EditRequest) -> dict:
    """Change the copy. The draft keeps waiting, and approve sends the edited version."""
    row = _load_waiting(draft_id, body.version)
    changes = body.model_dump(exclude_none=True, exclude={"version"})
    if not changes:
        raise HTTPException(status_code=400, detail="send at least one field to change")
    changed = ", ".join(sorted(changes))
    prospect = dict(row["prospect"])
    if crm_id := changes.pop("crm_id", None):
        prospect["crm_id"] = crm_id
    generated = _parse({**row["generated"], **changes}).model_dump()

    saved = db.update_waiting_draft(
        str(draft_id),
        body.version,
        prospect=prospect,
        generated=generated,
        feedback={
            "signal_type": row["signal"]["type"],
            "outcome": "edited",
            "original_text": _emails(row["generated"]),
            "notes": f"changed: {changed}",
        },
    )
    if not saved:
        raise _not_waiting(_load_draft(draft_id))
    return {"status": "edited", "version": body.version + 1, "generated": generated}


@router.post("/drafts/{draft_id}/ignore")
def ignore(draft_id: UUID, body: IgnoreRequest | None = None) -> dict:
    row = _load_waiting(draft_id)
    reason = (body.reason if body else "") or "no_reason_given"
    saved = db.ignore_draft(
        str(draft_id),
        reason=reason,
        feedback={
            "signal_type": row["signal"]["type"],
            "outcome": "ignored",
            "ignore_reason": reason,
        },
    )
    if not saved:
        raise _not_waiting(_load_draft(draft_id))
    return {"status": "ignored", "reason": reason}


@router.post("/drafts/{draft_id}/resolve")
def resolve(draft_id: UUID, body: ResolveRequest) -> dict:
    """Finish a draft whose Gong result is unknown, after a person has looked in Gong."""
    row = _load_draft(draft_id)
    saved = db.resolve_draft(
        str(draft_id),
        enrolled=body.enrolled,
        feedback={
            "signal_type": row["signal"]["type"],
            "outcome": "approved" if body.enrolled else "not_enrolled",
            "final_sent_text": _emails(row["generated"]) if body.enrolled else None,
            "notes": "a person checked Gong",
        },
    )
    if not saved:
        raise HTTPException(
            status_code=409,
            detail=f"nothing to resolve: the draft is {row['outcome'] or 'waiting for review'}",
        )
    return {"status": "approved" if body.enrolled else "waiting"}
