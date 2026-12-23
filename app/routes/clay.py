import logging

from fastapi import APIRouter, HTTPException

from app import db, gemini
from app.schemas import ClayPayload, DraftResponse

log = logging.getLogger(__name__)

router = APIRouter()


@router.post("/clay-signal", response_model=DraftResponse)
def receive_signal(payload: ClayPayload) -> DraftResponse:
    """Receive a Clay signal, generate outreach via Gemini, persist as a draft."""
    log.info(
        "received clay signal: type=%s prospect=%s company=%s",
        payload.signal.type,
        payload.prospect.email,
        payload.company.name,
    )

    try:
        generated = gemini.generate_draft(payload)
    except Exception as e:
        log.exception("gemini generation failed")
        raise HTTPException(status_code=502, detail=f"gemini failed: {e}") from e

    draft_id = db.insert_draft(
        prospect=payload.prospect.model_dump(),
        signal=payload.signal.model_dump(mode="json"),
        company=payload.company.model_dump(),
        generated=generated.model_dump(),
        assigned_sdr=payload.assigned_sdr,
    )
    log.info("persisted draft id=%s", draft_id)

    # TODO once Slack is approved: post to Slack + db.update_draft(draft_id, slack_ts=...)

    return DraftResponse(draft_id=draft_id, generated=generated)
