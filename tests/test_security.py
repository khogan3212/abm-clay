"""Access and input checks that must hold before the service is exposed."""

import httpx
from fastapi.testclient import TestClient

from app import gemini
from app.config import Settings
from app.main import app, settings
from app.schemas import ClayPayload
from tests.conftest import TEST_ENV

client = TestClient(app)
DRAFT = "/admin/drafts/11111111-1111-1111-1111-111111111111/approve"


def test_token_required_when_set(monkeypatch, sample_clay_payload):
    monkeypatch.setattr(settings, "service_token", "s3cret")
    assert client.post(DRAFT).status_code == 401
    assert client.post(DRAFT, headers={"X-Service-Token": "nope"}).status_code == 401
    assert client.post("/clay-signal", json=sample_clay_payload).status_code == 401
    assert client.get("/health").status_code == 200


def test_api_docs_need_the_token_too(monkeypatch):
    assert client.get("/docs").status_code == 200
    monkeypatch.setattr(settings, "service_token", "s3cret")
    for path in ("/docs", "/openapi.json"):
        assert client.get(path).status_code == 401
        assert client.get(path, headers={"X-Service-Token": "s3cret"}).status_code == 200
    assert client.get("/redoc").status_code == 404


def test_token_accepted(monkeypatch, sample_clay_payload, mock_gemini, mock_db):
    monkeypatch.setattr(settings, "service_token", "s3cret")
    r = client.post("/clay-signal", json=sample_clay_payload, headers={"X-Service-Token": "s3cret"})
    assert r.status_code == 200


def test_malformed_draft_id_is_rejected():
    assert client.post("/admin/drafts/not-a-uuid/approve").status_code == 422


def test_gemini_key_stays_out_of_errors(monkeypatch, sample_clay_payload):
    real_client = httpx.Client

    def deny(request):
        assert request.headers["x-goog-api-key"] == "test-key"
        return httpx.Response(403, text="denied")

    monkeypatch.setattr(
        gemini.httpx, "Client", lambda **kw: real_client(transport=httpx.MockTransport(deny))
    )
    try:
        gemini.generate_draft(ClayPayload(**sample_clay_payload))
    except httpx.HTTPStatusError as e:
        assert "test-key" not in str(e)
    else:
        raise AssertionError("expected an error")


def test_a_developers_env_file_cannot_change_the_tests(tmp_path):
    env = tmp_path / ".env"
    env.write_text("".join(f"{name}=from-dotenv\n" for name in TEST_ENV))
    assert Settings(_env_file=env) == Settings(_env_file=None)
    assert {name.upper() for name in Settings.model_fields} == set(TEST_ENV)
