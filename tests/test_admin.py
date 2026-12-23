"""Integration tests for the admin approve/edit/ignore endpoints.

Mocks DB and Gong to keep tests hermetic.
"""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


@pytest.fixture
def fake_draft_row(sample_clay_payload, fake_generated_draft) -> dict:
    """A row as it would come back from the drafts table."""
    return {
        "id": "11111111-1111-1111-1111-111111111111",
        "prospect": sample_clay_payload["prospect"],
        "signal": {**sample_clay_payload["signal"], "type": "hiring_intelligence"},
        "company": sample_clay_payload["company"],
        "generated": fake_generated_draft,
        "assigned_sdr": "rep@example.com",
        "outcome": None,
    }


@pytest.fixture
def mock_load_draft(monkeypatch, fake_draft_row):
    """Patch the route's _load_draft helper to return our fake row."""
    from app.routes import admin

    monkeypatch.setattr(admin, "_load_draft", lambda draft_id: fake_draft_row)
    return fake_draft_row


@pytest.fixture
def mock_db_writes(monkeypatch):
    """Patch db.update_draft + db.insert_feedback so we don't hit Postgres."""
    from app.routes import admin as admin_routes

    fake_update = MagicMock()
    fake_insert = MagicMock()
    monkeypatch.setattr(admin_routes.db, "update_draft", fake_update)
    monkeypatch.setattr(admin_routes.db, "insert_feedback", fake_insert)
    return {"update_draft": fake_update, "insert_feedback": fake_insert}


def test_approve_success(mock_load_draft, mock_db_writes, monkeypatch):
    from app.routes import admin as admin_routes

    fake_enroll = MagicMock(return_value={"prospect_id": "prosp_xyz", "applied_overrides": 4})
    monkeypatch.setattr(admin_routes.gong, "enroll_prospect", fake_enroll)

    r = client.post(
        "/admin/drafts/11111111-1111-1111-1111-111111111111/approve",
        json={},
    )

    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "approved"
    assert body["prospect_id"] == "prosp_xyz"
    assert body["applied_overrides"] == 4

    fake_enroll.assert_called_once()
    mock_db_writes["update_draft"].assert_called_once()
    update_kwargs = mock_db_writes["update_draft"].call_args.kwargs
    assert update_kwargs["outcome"] == "approved"
    assert update_kwargs["gong_prospect_id"] == "prosp_xyz"
    mock_db_writes["insert_feedback"].assert_called_once()


def test_approve_rejects_already_processed(mock_load_draft, mock_db_writes, monkeypatch):
    from app.routes import admin as admin_routes

    mock_load_draft["outcome"] = "ignored"
    fake_enroll = MagicMock()
    monkeypatch.setattr(admin_routes.gong, "enroll_prospect", fake_enroll)

    r = client.post(
        "/admin/drafts/11111111-1111-1111-1111-111111111111/approve",
        json={},
    )

    assert r.status_code == 409
    fake_enroll.assert_not_called()


def test_approve_propagates_gong_error(mock_load_draft, mock_db_writes, monkeypatch):
    from app.routes import admin as admin_routes

    def boom(*a, **kw):
        raise admin_routes.gong.GongError("403 forbidden")

    monkeypatch.setattr(admin_routes.gong, "enroll_prospect", boom)

    r = client.post(
        "/admin/drafts/11111111-1111-1111-1111-111111111111/approve",
        json={},
    )

    assert r.status_code == 502
    assert "403 forbidden" in r.text
    mock_db_writes["update_draft"].assert_not_called()


def test_edit_pushes_draft_only(mock_load_draft, mock_db_writes, monkeypatch):
    from app.routes import admin as admin_routes

    fake_draft = MagicMock(return_value="prosp_drafted")
    monkeypatch.setattr(admin_routes.gong, "create_draft_only", fake_draft)

    r = client.post("/admin/drafts/11111111-1111-1111-1111-111111111111/edit")

    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "edited"
    assert body["prospect_id"] == "prosp_drafted"
    fake_draft.assert_called_once()
    update_kwargs = mock_db_writes["update_draft"].call_args.kwargs
    assert update_kwargs["outcome"] == "edited"


def test_ignore_logs_reason(mock_load_draft, mock_db_writes):
    r = client.post(
        "/admin/drafts/11111111-1111-1111-1111-111111111111/ignore",
        json={"reason": "wrong persona"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ignored"
    assert body["reason"] == "wrong persona"
    update_kwargs = mock_db_writes["update_draft"].call_args.kwargs
    assert update_kwargs["outcome"] == "ignored"
    assert update_kwargs["ignore_reason"] == "wrong persona"
    feedback_kwargs = mock_db_writes["insert_feedback"].call_args.kwargs
    assert feedback_kwargs["ignore_reason"] == "wrong persona"


def test_ignore_with_blank_reason_uses_default(mock_load_draft, mock_db_writes):
    r = client.post(
        "/admin/drafts/11111111-1111-1111-1111-111111111111/ignore",
        json={"reason": ""},
    )
    assert r.status_code == 200
    update_kwargs = mock_db_writes["update_draft"].call_args.kwargs
    assert update_kwargs["ignore_reason"] == "no_reason_given"
