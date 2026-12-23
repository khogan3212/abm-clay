import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert "signals_loaded" in body


def test_clay_signal_happy_path(sample_clay_payload, mock_gemini, mock_db):
    r = client.post("/clay-signal", json=sample_clay_payload)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["draft_id"] == "00000000-0000-0000-0000-000000000001"
    assert body["generated"]["signal_summary"].startswith("Analytic Engine")
    assert len(body["generated"]["email_sequence"]) == 4
    mock_gemini.assert_called_once()
    mock_db["insert_draft"].assert_called_once()


def test_clay_signal_missing_email(sample_clay_payload, mock_gemini, mock_db):
    sample_clay_payload["prospect"].pop("email")
    r = client.post("/clay-signal", json=sample_clay_payload)
    assert r.status_code == 422  # Pydantic validation
    mock_gemini.assert_not_called()
    mock_db["insert_draft"].assert_not_called()


def test_clay_signal_normalizes_signal_type(sample_clay_payload, mock_gemini, mock_db):
    sample_clay_payload["signal"]["type"] = "  Hiring_Intelligence  "
    r = client.post("/clay-signal", json=sample_clay_payload)
    assert r.status_code == 200
    # The mock was called — inspect what payload it received
    called_with = mock_gemini.call_args[0][0]
    assert called_with.signal.type == "hiring_intelligence"


@pytest.mark.parametrize(
    ("sent", "kept"),
    [
        ("", None),
        ("  ", None),
        ("n/a", None),
        (None, None),
        (["x"], None),
        (250, 250),
        (250.0, 250),
        ("1,250", 1250),
        ("51-200", "51-200"),
        ("10,000+", "10,000+"),
    ],
)
def test_employee_count_never_rejects_a_signal(
    sample_clay_payload, mock_gemini, mock_db, sent, kept
):
    sample_clay_payload["company"]["employee_count"] = sent
    r = client.post("/clay-signal", json=sample_clay_payload)
    assert r.status_code == 200, r.text
    assert mock_db["insert_draft"].call_args.kwargs["company"]["employee_count"] == kept


def test_blank_and_numeric_optional_fields_are_accepted(
    sample_clay_payload, mock_gemini, mock_db
):
    sample_clay_payload["prospect"] |= {"phone": 15550100, "title": " ", "crm_id": 42}
    assert client.post("/clay-signal", json=sample_clay_payload).status_code == 200
    saved = mock_db["insert_draft"].call_args.kwargs["prospect"]
    assert (saved["phone"], saved["title"], saved["crm_id"]) == ("15550100", None, "42")
