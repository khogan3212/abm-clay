"""Gong Engage API client.

Three endpoints, called in sequence on approve:
  1. POST /v2/prospects                            → creates the prospect, returns prospectId
  2. POST /v2/flows/prospects/assign               → enrolls the prospect in a flow
  3. PUT  /v2/flows/prospects/content-override     → injects the Gemini-generated copy per step

NOTE: this is built against the contract documented in docs/gong-api-notes.md.
If the real API responses differ, adjust here and update the docs.
"""

import logging

import httpx

from app.config import settings
from app.schemas import Company, GeneratedDraft, Prospect

log = logging.getLogger(__name__)


class GongError(RuntimeError):
    """Raised when a Gong API call fails or returns an unexpected shape."""


def _client() -> httpx.Client:
    return httpx.Client(
        base_url=settings.gong_base_url,
        headers={
            "Authorization": f"Bearer {settings.gong_api_key}",
            "Content-Type": "application/json",
        },
        timeout=30.0,
    )


def create_prospect(prospect: Prospect, company: Company) -> str:
    """Create (or look up) a prospect in Gong Engage. Returns the prospectId."""
    body: dict = {
        "firstName": prospect.first_name,
        "lastName": prospect.last_name,
        "emailAddress": prospect.email,
        "companyName": company.name,
    }
    if prospect.linkedin_url:
        body["linkedInUrl"] = prospect.linkedin_url
    if prospect.title:
        body["title"] = prospect.title
    if prospect.phone:
        body["phoneNumbers"] = [{"type": "WORK", "number": prospect.phone}]

    with _client() as c:
        resp = c.post("/v2/prospects", json=body)

    # 409 = duplicate; fall through to lookup by email
    if resp.status_code == 409:
        log.info("prospect already exists in Gong, looking up by email")
        return _lookup_prospect_by_email(prospect.email)

    if not resp.is_success:
        raise GongError(f"create_prospect failed: {resp.status_code} {resp.text}")

    data = resp.json()
    prospect_id = data.get("prospectId") or data.get("id")
    if not prospect_id:
        raise GongError(f"create_prospect returned no prospectId: {data}")
    return str(prospect_id)


def _lookup_prospect_by_email(email: str) -> str:
    with _client() as c:
        resp = c.get("/v2/prospects", params={"email": email})
    if not resp.is_success:
        raise GongError(f"lookup_prospect_by_email failed: {resp.status_code} {resp.text}")
    data = resp.json()
    # API may return a list or single object — handle both
    if isinstance(data, dict) and "prospects" in data:
        items = data["prospects"]
    elif isinstance(data, list):
        items = data
    else:
        items = [data]
    if not items:
        raise GongError(f"prospect not found by email: {email}")
    pid = items[0].get("prospectId") or items[0].get("id")
    if not pid:
        raise GongError(f"lookup returned no id: {items[0]}")
    return str(pid)


def assign_to_flow(prospect_id: str, owner_email: str, flow_id: str | None = None) -> None:
    """Enroll a prospect in a Gong flow under the given owner."""
    target_flow = flow_id or settings.gong_flow_id
    if not target_flow:
        raise GongError("no flow_id provided and GONG_FLOW_ID is not set")

    body = {
        "flowId": target_flow,
        "prospectIds": [prospect_id],
        "ownerEmail": owner_email,
    }
    with _client() as c:
        resp = c.post("/v2/flows/prospects/assign", json=body)
    if not resp.is_success:
        raise GongError(f"assign_to_flow failed: {resp.status_code} {resp.text}")


def override_content(
    prospect_id: str, generated: GeneratedDraft, flow_id: str | None = None
) -> int:
    """Inject Gemini-generated email content into the flow's steps.

    Returns the number of overrides Gong reported as applied (if known).
    """
    target_flow = flow_id or settings.gong_flow_id
    if not target_flow:
        raise GongError("no flow_id provided and GONG_FLOW_ID is not set")

    overrides = [
        {"stepIndex": i + 1, "subject": step.subject, "body": step.body}
        for i, step in enumerate(generated.email_sequence)
    ]
    body = {
        "flowId": target_flow,
        "prospectId": prospect_id,
        "overrides": overrides,
    }
    with _client() as c:
        resp = c.put("/v2/flows/prospects/content-override", json=body)
    if not resp.is_success:
        raise GongError(f"override_content failed: {resp.status_code} {resp.text}")
    data = resp.json() if resp.text else {}
    return int(data.get("appliedOverrides", len(overrides)))


def enroll_prospect(
    prospect: Prospect,
    company: Company,
    generated: GeneratedDraft,
    owner_email: str,
    flow_id: str | None = None,
) -> dict:
    """Full approve flow: create → assign → override. Returns summary dict."""
    prospect_id = create_prospect(prospect, company)
    assign_to_flow(prospect_id, owner_email, flow_id=flow_id)
    applied = override_content(prospect_id, generated, flow_id=flow_id)
    return {"prospect_id": prospect_id, "applied_overrides": applied}


def create_draft_only(prospect: Prospect, company: Company) -> str:
    """For the 'edit' branch: create the prospect but don't assign to a flow.
    They'll appear in the SDR's prospect list for manual polish.
    """
    return create_prospect(prospect, company)
