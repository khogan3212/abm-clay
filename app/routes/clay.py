import logging

from fastapi import APIRouter, HTTPException

from app import db, gemini
from app.schemas import ClayPayload, DraftResponse, GeneratedDraft

log = logging.getLogger(__name__)

router = APIRouter()


def _duplicate(draft: dict) -> DraftResponse:
    log.info("signal already has draft id=%s", draft["id"])
    return DraftResponse(
        draft_id=draft["id"],
        version=draft["version"],
        # Shown as stored, because a draft from an older version may not pass today's rules.
        generated=GeneratedDraft.model_construct(**draft["generated"]),
        duplicate=True,
    )


@router.post("/clay-signal", response_model=DraftResponse)
def receive_signal(payload: ClayPayload) -> DraftResponse:
    """Receive a Clay signal, generate outreach via Gemini, persist as a draft."""
    log.info(
        "received clay signal: type=%s prospect=%s company=%s",
        payload.signal.type,
        payload.prospect.email,
        payload.company.name,
    )

    key = payload.idempotency_key()
    if existing := db.get_draft_by_key(key):
        return _duplicate(existing)

    try:
        generated = gemini.generate_draft(payload)
    except Exception as e:
        log.exception("gemini generation failed")
        raise HTTPException(status_code=502, detail=f"gemini failed: {e}") from e

    draft_id = db.insert_draft(
        idempotency_key=key,
        prospect=payload.prospect.model_dump(),
        signal=payload.signal.model_dump(mode="json"),
        company=payload.company.model_dump(),
        generated=generated.model_dump(),
        assigned_sdr=payload.assigned_sdr,
    )
    if draft_id is None:  # the same signal arrived twice at once and the other request won
        return _duplicate(db.get_draft_by_key(key))
    log.info("persisted draft id=%s", draft_id)

    # Slack is not built. A notification with this draft id would go here.

    return DraftResponse(draft_id=draft_id, version=1, generated=generated)
