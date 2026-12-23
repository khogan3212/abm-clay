"""Unit tests for app/gong.py. Mocks httpx; no real Gong calls."""

from unittest.mock import MagicMock, patch

import pytest

from app import gong
from app.schemas import Company, EmailStep, GeneratedDraft, Prospect


@pytest.fixture
def sample_prospect() -> Prospect:
    return Prospect(
        first_name="Ada",
        last_name="Lovelace",
        email="ada@example.com",
        title="VP Engineering",
        linkedin_url="https://linkedin.com/in/adalovelace",
    )


@pytest.fixture
def sample_company() -> Company:
    return Company(name="Analytic Engine Inc", domain="analytic-engine.example")


@pytest.fixture
def sample_generated() -> GeneratedDraft:
    return GeneratedDraft(
        signal_summary="They posted a Director of Growth role.",
        email_sequence=[
            EmailStep(subject="s1", body="b1"),
            EmailStep(subject="s2", body="b2"),
            EmailStep(subject="s3", body="b3"),
            EmailStep(subject="s4", body="b4"),
        ],
        call_hook="hook",
        linkedin_connection="conn",
        linkedin_inmail="inmail",
    )


def _mock_response(
    status_code: int, json_data: dict | list | None = None, text: str = ""
) -> MagicMock:
    m = MagicMock()
    m.status_code = status_code
    m.is_success = 200 <= status_code < 300
    m.json.return_value = json_data
    m.text = text or (str(json_data) if json_data else "")
    return m


def test_create_prospect_success(sample_prospect, sample_company):
    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.post.return_value = _mock_response(201, {"prospectId": "prosp_abc123"})

    with patch.object(gong, "_client", return_value=mock_client):
        pid = gong.create_prospect(sample_prospect, sample_company)

    assert pid == "prosp_abc123"
    mock_client.post.assert_called_once()
    call_args = mock_client.post.call_args
    assert call_args.args[0] == "/v2/prospects"
    body = call_args.kwargs["json"]
    assert body["firstName"] == "Ada"
    assert body["emailAddress"] == "ada@example.com"
    assert body["linkedInUrl"] == "https://linkedin.com/in/adalovelace"
    assert body["companyName"] == "Analytic Engine Inc"


def test_create_prospect_duplicate_falls_back_to_lookup(sample_prospect, sample_company):
    """409 from create → lookup by email."""
    create_client = MagicMock()
    create_client.__enter__.return_value = create_client
    create_client.post.return_value = _mock_response(409, {"error": "duplicate"})

    lookup_client = MagicMock()
    lookup_client.__enter__.return_value = lookup_client
    lookup_client.get.return_value = _mock_response(200, [{"prospectId": "prosp_existing"}])

    with patch.object(gong, "_client", side_effect=[create_client, lookup_client]):
        pid = gong.create_prospect(sample_prospect, sample_company)

    assert pid == "prosp_existing"


def test_create_prospect_failure_raises(sample_prospect, sample_company):
    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.post.return_value = _mock_response(403, text="forbidden")

    with patch.object(gong, "_client", return_value=mock_client):
        with pytest.raises(gong.GongError, match="403"):
            gong.create_prospect(sample_prospect, sample_company)


def test_assign_to_flow_uses_settings_default(monkeypatch):
    monkeypatch.setattr(gong.settings, "gong_flow_id", "flow_default")

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.post.return_value = _mock_response(200, {})

    with patch.object(gong, "_client", return_value=mock_client):
        gong.assign_to_flow("prosp_abc", "rep@example.com")

    body = mock_client.post.call_args.kwargs["json"]
    assert body["flowId"] == "flow_default"
    assert body["prospectIds"] == ["prosp_abc"]
    assert body["ownerEmail"] == "rep@example.com"


def test_assign_to_flow_explicit_flow_overrides(monkeypatch):
    monkeypatch.setattr(gong.settings, "gong_flow_id", "flow_default")

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.post.return_value = _mock_response(200, {})

    with patch.object(gong, "_client", return_value=mock_client):
        gong.assign_to_flow("prosp_abc", "rep@example.com", flow_id="flow_override")

    body = mock_client.post.call_args.kwargs["json"]
    assert body["flowId"] == "flow_override"


def test_assign_to_flow_no_flow_id_raises(monkeypatch):
    monkeypatch.setattr(gong.settings, "gong_flow_id", "")
    with pytest.raises(gong.GongError, match="no flow_id"):
        gong.assign_to_flow("prosp_abc", "rep@example.com")


def test_override_content_builds_per_step_overrides(sample_generated, monkeypatch):
    monkeypatch.setattr(gong.settings, "gong_flow_id", "flow_default")

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.put.return_value = _mock_response(200, {"appliedOverrides": 4})

    with patch.object(gong, "_client", return_value=mock_client):
        n = gong.override_content("prosp_abc", sample_generated)

    assert n == 4
    body = mock_client.put.call_args.kwargs["json"]
    assert body["flowId"] == "flow_default"
    assert body["prospectId"] == "prosp_abc"
    assert len(body["overrides"]) == 4
    assert body["overrides"][0] == {"stepIndex": 1, "subject": "s1", "body": "b1"}
    assert body["overrides"][3] == {"stepIndex": 4, "subject": "s4", "body": "b4"}


def test_enroll_prospect_full_flow(sample_prospect, sample_company, sample_generated, monkeypatch):
    monkeypatch.setattr(gong.settings, "gong_flow_id", "flow_default")

    create_client = MagicMock()
    create_client.__enter__.return_value = create_client
    create_client.post.return_value = _mock_response(201, {"prospectId": "prosp_new"})

    assign_client = MagicMock()
    assign_client.__enter__.return_value = assign_client
    assign_client.post.return_value = _mock_response(200, {})

    override_client = MagicMock()
    override_client.__enter__.return_value = override_client
    override_client.put.return_value = _mock_response(200, {"appliedOverrides": 4})

    with patch.object(gong, "_client", side_effect=[create_client, assign_client, override_client]):
        result = gong.enroll_prospect(
            sample_prospect, sample_company, sample_generated, owner_email="rep@example.com"
        )

    assert result == {"prospect_id": "prosp_new", "applied_overrides": 4}
