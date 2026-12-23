"""The review endpoints on a real Postgres, with a fake Gong."""

import json
import threading
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest
from fastapi.testclient import TestClient

from app import db
from app.config import settings
from app.main import app

client = TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def draft(pg, mock_gemini, sample_clay_payload):
    """A waiting draft's URL."""
    r = client.post("/clay-signal", json=sample_clay_payload)
    assert r.status_code == 200, r.text
    return f"/admin/drafts/{r.json()['draft_id']}"


def outcome(url):
    return client.get(url).json()["outcome"]


def approve(url, version=None):
    """Approve the version given, or else the current one."""
    return client.post(f"{url}/approve", json={"version": version or read_version(url)})


def edit(url, changes, version=None):
    return client.post(f"{url}/edit", json={"version": version or read_version(url), **changes})


def read_version(url):
    return client.get(url).json().get("version", 1)


def together(n, call):
    """Run call n times at the same moment."""
    gate = threading.Barrier(n)

    def run(_):
        gate.wait()
        return call()

    with ThreadPoolExecutor(n) as pool:
        return list(pool.map(run, range(n)))


def test_approve_enrolls_and_records(draft, fake_gong, pg):
    r = approve(draft)
    assert r.status_code == 200, r.text
    assert r.json()["flow_instance_id"] == "900"
    assert fake_gong.enrollments[0]["flowInstanceOwnerEmail"] == "rep@example.com"
    row = client.get(draft).json()
    assert (row["outcome"], row["gong_flow_instance_id"]) == ("approved", "900")
    [feedback] = pg("SELECT * FROM feedback")
    assert (feedback["outcome"], feedback["signal_type"]) == ("approved", "hiring_intelligence")
    assert approve(draft).status_code == 409
    assert len(fake_gong.enrollments) == 1


def test_simultaneous_approvals_enroll_once(draft, fake_gong, pg):
    codes = together(8, lambda: approve(draft).status_code)
    assert sorted(codes) == [200] + [409] * 7
    assert len(fake_gong.enrollments) == 1
    assert pg("SELECT count(*) AS n FROM feedback")[0]["n"] == 1


def test_a_refusal_leaves_the_draft_waiting(draft, fake_gong):
    works = fake_gong.assign
    fake_gong.assign = lambda body: httpx.Response(403, text="no license")
    r = approve(draft)
    assert r.status_code == 502 and "not enrolled" in r.text and "no license" in r.text
    assert outcome(draft) is None
    fake_gong.assign = works
    assert approve(draft).status_code == 200


def test_a_timeout_blocks_retries_until_a_person_checks(draft, fake_gong):
    works = fake_gong.assign

    def hang(body):
        raise httpx.ReadTimeout("slow")

    fake_gong.assign = hang
    r = approve(draft)
    assert r.status_code == 502 and "unknown" in r.text
    row = client.get(draft).json()
    assert row["outcome"] == "check_gong" and "crm-1" in row["last_error"]

    fake_gong.assign = works
    assert "/resolve" in approve(draft).text
    assert approve(draft).status_code == 409
    assert client.post(f"{draft}/ignore").status_code == 409
    assert edit(draft, {"call_hook": "x"}).status_code == 409
    assert len(fake_gong.enrollments) == 1

    assert client.post(f"{draft}/resolve", json={"enrolled": False}).status_code == 200
    assert approve(draft).status_code == 200
    assert client.post(f"{draft}/resolve", json={"enrolled": False}).status_code == 409


def test_resolve_can_confirm_the_enrollment(draft, fake_gong):
    fake_gong.assign = lambda body: httpx.Response(500)
    approve(draft)
    assert client.post(f"{draft}/resolve", json={"enrolled": True}).json()["status"] == "approved"
    assert outcome(draft) == "approved"


def test_a_crash_after_enrolling_is_recoverable(draft, fake_gong, pg, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("database went away")

    monkeypatch.setattr(db, "finish_approval", broken)
    assert approve(draft).status_code == 500
    assert outcome(draft) == "approving"
    # It could still be running, so nobody can resolve it yet.
    assert client.post(f"{draft}/resolve", json={"enrolled": True}).status_code == 409
    pg("UPDATE drafts SET claimed_at = now() - interval '11 minutes'")
    assert client.post(f"{draft}/resolve", json={"enrolled": True}).status_code == 200


@pytest.mark.parametrize("name", ["gong_base_url", "gong_access_key", "gong_flow_id"])
def test_missing_settings_stop_approval_before_gong(draft, fake_gong, monkeypatch, name):
    monkeypatch.setattr(settings, name, "")
    r = approve(draft)
    assert r.status_code == 400 and name.upper() in r.text
    assert fake_gong.requests == [] and outcome(draft) is None


def test_crm_id_can_be_added_later(pg, mock_gemini, fake_gong, sample_clay_payload):
    del sample_clay_payload["prospect"]["crm_id"]
    draft_id = client.post("/clay-signal", json=sample_clay_payload).json()["draft_id"]
    url = f"/admin/drafts/{draft_id}"
    r = approve(url)
    assert r.status_code == 400 and "crm_id" in r.text
    edit(url, {"crm_id": "crm-9"})
    assert approve(url).status_code == 200
    assert fake_gong.enrollments[0]["crmProspectsIds"] == ["crm-9"]


def test_edited_copy_is_what_gets_sent(draft, fake_gong, pg):
    emails = [{"subject": f"New {n}", "body": f"Edited {n}"} for n in range(4)]
    r = edit(draft, {"email_sequence": emails})
    assert r.status_code == 200, r.text
    assert outcome(draft) is None
    approve(draft)
    steps = fake_gong.enrollments[0]["overrides"]["steps"]
    assert [s["subject"] for s in steps] == ["New 0", "New 1", "New 2", "New 3"]
    edited, approved = pg("SELECT * FROM feedback ORDER BY created_at")
    assert "Hi Ada" in edited["original_text"]
    assert json.loads(approved["final_sent_text"])[0]["body"] == "Edited 0"


def test_an_edit_must_keep_the_rules(draft):
    one = [{"subject": "s", "body": "b"}]
    assert edit(draft, {"email_sequence": one}).status_code == 422
    assert edit(draft, {}).status_code == 400


def test_ignore_logs_the_reason(draft, fake_gong, pg):
    r = client.post(f"{draft}/ignore", json={"reason": "wrong persona"})
    assert r.json() == {"status": "ignored", "reason": "wrong persona"}
    assert pg("SELECT ignore_reason FROM feedback")[0]["ignore_reason"] == "wrong persona"
    assert approve(draft).status_code == 409
    assert fake_gong.requests == []


def test_ignore_needs_no_body(draft):
    assert client.post(f"{draft}/ignore").json()["reason"] == "no_reason_given"


def test_unknown_draft(pg):
    url = "/admin/drafts/11111111-1111-1111-1111-111111111111"
    assert client.get(url).status_code == 404
    assert approve(url).status_code == 404


def test_a_repeated_signal_returns_the_first_draft(pg, mock_gemini, sample_clay_payload):
    first = client.post("/clay-signal", json=sample_clay_payload).json()
    sample_clay_payload["prospect"]["email"] = "ADA@example.com"
    sample_clay_payload["signal"]["detected_at"] = "2026-05-15T14:00:00+02:00"
    second = client.post("/clay-signal", json=sample_clay_payload).json()
    assert second["draft_id"] == first["draft_id"]
    assert (first["duplicate"], second["duplicate"]) == (False, True)
    assert mock_gemini.call_count == 1



def test_context_that_changes_daily_is_still_the_same_signal(pg, mock_gemini, sample_clay_payload):
    def send(**signal):
        sample_clay_payload["signal"].update(signal)
        return client.post("/clay-signal", json=sample_clay_payload).json()["duplicate"]

    assert not send(context={"posted_days_ago": 3})
    assert send(context={"posted_days_ago": 4})
    assert not send(detected_at="2026-06-15T12:00:00Z")
    # With an ID, the time no longer matters.
    assert not send(event_id="job-1")
    assert send(detected_at="2026-06-16T12:00:00Z")
    assert not send(event_id="job-2")


def test_overlapping_edits_do_not_lose_one(draft):
    hooks = iter(["first", "second"])
    codes = together(2, lambda: edit(draft, {"call_hook": next(hooks)}, version=1).status_code)
    assert sorted(codes) == [200, 409]
    r = edit(draft, {"linkedin_inmail": "stale"}, version=1)
    assert r.status_code == 409 and "now version 2" in r.text


def test_an_edit_that_lands_during_another_wins_once(draft, monkeypatch):
    save, nested = db.update_waiting_draft, []

    def slow(*args, **kwargs):
        monkeypatch.setattr(db, "update_waiting_draft", save)
        nested.append(edit(draft, {"call_hook": "theirs"}).status_code)
        return save(*args, **kwargs)

    monkeypatch.setattr(db, "update_waiting_draft", slow)
    assert edit(draft, {"linkedin_inmail": "mine"}).status_code == 409
    assert nested == [200] and client.get(draft).json()["generated"]["call_hook"] == "theirs"


def test_only_the_version_that_was_read_can_be_approved(draft, fake_gong, monkeypatch):
    assert edit(draft, {"call_hook": "new"}).json()["version"] == 2
    assert client.post(f"{draft}/approve", json={}).status_code == 422
    assert approve(draft, version=1).status_code == 409

    claim = db.claim_draft

    def late(*args):  # an edit lands between the check and the claim
        monkeypatch.setattr(db, "claim_draft", claim)
        edit(draft, {"call_hook": "newer"})
        return claim(*args)

    monkeypatch.setattr(db, "claim_draft", late)
    assert approve(draft, version=2).status_code == 409
    assert fake_gong.requests == [] and outcome(draft) is None
    assert approve(draft, version=3).status_code == 200


def test_a_blank_crm_id_is_refused_or_ignored(draft, sample_clay_payload):
    for blank in ("", "  "):
        assert edit(draft, {"crm_id": blank}).status_code == 422
    sample_clay_payload["prospect"]["crm_id"] = "  "
    sample_clay_payload["signal"]["event_id"] = "other"
    r = client.post("/clay-signal", json=sample_clay_payload).json()
    r = approve(f"/admin/drafts/{r['draft_id']}")
    assert r.status_code == 400 and "crm_id" in r.text


def test_characters_postgres_cannot_store_are_dropped(pg, mock_gemini, sample_clay_payload):
    sample_clay_payload["signal"]["context"] = {"a\0": ["b\0", "\ud800c", float("nan")]}
    r = client.post(
        "/clay-signal",
        content=json.dumps(sample_clay_payload),
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 200, r.text
    url = f"/admin/drafts/{r.json()['draft_id']}"
    assert client.get(url).json()["signal"]["context"] == {"a": ["b", "c", None]}
    assert edit(url, {"call_hook": "x\0", "crm_id": "7\0"}).status_code == 200
    assert client.post(f"{url}/ignore", json={"reason": "no\0"}).json()["reason"] == "no"

    sample_clay_payload["signal"] |= {"context": '{"a": "b\\u0000"}', "event_id": "text"}
    assert client.post("/clay-signal", json=sample_clay_payload).status_code == 200


def test_simultaneous_signals_make_one_draft(pg, mock_gemini, sample_clay_payload):
    answers = together(6, lambda: client.post("/clay-signal", json=sample_clay_payload).json())
    assert len({a["draft_id"] for a in answers}) == 1
    assert pg("SELECT count(*) AS n FROM drafts")[0]["n"] == 1


def test_schema_updates_an_older_database(pg):
    from app import migrate

    pg("DROP TABLE drafts CASCADE")
    pg(
        "CREATE TABLE drafts (id UUID PRIMARY KEY DEFAULT gen_random_uuid(), outcome TEXT, "
        "created_at TIMESTAMPTZ DEFAULT now(), prospect JSONB, signal JSONB, company JSONB, "
        "generated JSONB, assigned_sdr TEXT, slack_ts TEXT, ignore_reason TEXT, "
        "CONSTRAINT drafts_outcome_check CHECK (outcome IN ('approved', 'edited')))"
    )
    pg("INSERT INTO drafts (outcome) VALUES ('edited')")
    migrate.main()
    pg("INSERT INTO drafts (outcome) VALUES ('check_gong')")
    assert len(pg("SELECT idempotency_key FROM drafts")) == 2
    pg("DROP TABLE drafts, feedback CASCADE")  # the next test builds them afresh
