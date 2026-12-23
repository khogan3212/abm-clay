"""Gong Engage API client: add one prospect to a flow with the approved copy.

Two calls:
  1. POST /v2/flows/steps             → read the flow's steps
  2. POST /v2/flows/prospects/assign  → enroll, with our copy in the same request

The copy travels with the enrollment, so there is no moment when the prospect is in the flow with
the flow's own template text. The first call makes sure every email step gets our copy.

Built from Gong's public API reference (see docs/gong-api-notes.md) and never run against a live
Gong account.
"""

import html

import httpx

from app.config import settings
from app.schemas import GeneratedDraft

EMAIL_ACTIONS = {"SEND_EMAIL", "AUTO_SEND_EMAIL"}

# The request never reached Gong.
NOT_SENT = (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout, httpx.UnsupportedProtocol)


class GongError(RuntimeError):
    """The prospect was not enrolled. Safe to try again."""


class GongUnknown(RuntimeError):
    """The prospect may have been enrolled. Do not try again before checking in Gong."""


def missing_settings() -> list[str]:
    names = ("gong_base_url", "gong_access_key", "gong_access_key_secret")
    return [name.upper() for name in names if not getattr(settings, name)]


def _client() -> httpx.Client:
    return httpx.Client(
        base_url=settings.gong_base_url,
        auth=(settings.gong_access_key, settings.gong_access_key_secret),
        timeout=30.0,
    )


def _email_steps(client: httpx.Client, flow_id: str) -> list[dict]:
    """The flow's email steps, in order. Reads only, so any failure here is safe."""
    try:
        resp = client.post("/v2/flows/steps", json={"flowIds": [flow_id]})
        resp.raise_for_status()
        flow = next(f for f in resp.json()["flows"] if str(f["id"]) == flow_id)
        steps = [s for s in flow["steps"] if s["action"] in EMAIL_ACTIONS]
        return sorted(steps, key=lambda s: s["stepOrder"])
    except httpx.HTTPStatusError as e:
        r = e.response
        raise GongError(f"could not read flow {flow_id}: {r.status_code} {r.text}") from e
    except (httpx.HTTPError, ValueError, KeyError, TypeError, StopIteration) as e:
        raise GongError(f"could not read flow {flow_id}: {type(e).__name__}") from e


def _overrides(steps: list[dict], generated: GeneratedDraft) -> list[dict]:
    """One override per email step. Refuses a flow that would send any email we did not write."""
    emails = generated.email_sequence
    if len(steps) != len(emails):
        raise GongError(
            f"the flow has {len(steps)} email steps and the draft has {len(emails)} emails, "
            "so some template copy would be sent or some approved copy lost"
        )
    out = []
    for step, email in zip(steps, emails, strict=True):
        body = html.escape(email.body, quote=False).replace("\n", "<br>")
        override = {"number": step["stepOrder"], "body": f"<div>{body}</div>"}
        if not step.get("isReply"):  # Gong rejects a subject on a reply step
            override["subject"] = email.subject
        out.append(override)
    return out


def enroll_prospect(
    crm_id: str, generated: GeneratedDraft, owner_email: str, flow_id: str
) -> dict:
    """Enroll one CRM contact or lead. Raises GongError or GongUnknown unless Gong confirms it."""
    with _client() as client:
        body = {
            "crmProspectsIds": [crm_id],
            "flowId": flow_id,
            "flowInstanceOwnerEmail": owner_email,
            "overrides": {"steps": _overrides(_email_steps(client, flow_id), generated)},
        }
        try:
            resp = client.post("/v2/flows/prospects/assign", json=body)
        except NOT_SENT as e:
            raise GongError(f"could not reach Gong: {type(e).__name__}") from e
        except httpx.HTTPError as e:
            raise GongUnknown(f"no answer from Gong: {type(e).__name__}") from e

    if 400 <= resp.status_code < 500 and resp.status_code != 408:
        raise GongError(f"Gong refused the request: {resp.status_code} {resp.text}")
    if not resp.is_success:
        raise GongUnknown(f"Gong failed part-way: {resp.status_code} {resp.text}")
    return _read_answer(resp, crm_id)


def _read_answer(resp: httpx.Response, crm_id: str) -> dict:
    """A 200 can still mean the prospect was skipped, so look for them by ID."""
    try:
        data = resp.json()
        assigned = [p for p in data.get("prospectsAssigned") or [] if p["crmProspectId"] == crm_id]
        skipped = [
            p for p in data.get("prospectsNotAssigned") or [] if p["crmProspectId"] == crm_id
        ]
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise GongUnknown(f"Gong's answer could not be read: {type(e).__name__}") from e
    if assigned:
        return {
            "flow_instance_id": assigned[0].get("flowInstanceId"),
            "flow_instance_status": assigned[0].get("flowInstanceStatus"),
        }
    if skipped:
        why = f"{skipped[0].get('errorCode')} {skipped[0].get('errorMessage')}"
        raise GongError(f"Gong did not enroll the prospect: {why}")
    raise GongUnknown("Gong's answer does not mention the prospect")
