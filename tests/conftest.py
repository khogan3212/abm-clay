"""Test fixtures. Nothing here reaches real Gemini, Gong or Slack.

Tests that need Postgres run only when TEST_DATABASE_URL is set. They work inside a schema of their
own, which is dropped afterwards, so the tables already in that database are left alone.
"""

import json
import os
import uuid
from unittest.mock import MagicMock

import httpx
import psycopg
import pytest

# Set before any app import. Environment variables beat .env, so a developer's own .env cannot
# change what the tests see.
TEST_ENV = {
    "DATABASE_URL": "postgresql://test:test@127.0.0.1:1/test",
    "GEMINI_API_KEY": "test-key",
    "GEMINI_MODEL": "gemini-2.5-flash",
    "SERVICE_TOKEN": "",
    "DEFAULT_SDR_EMAIL": "",
    "GONG_BASE_URL": "https://gong.test",
    "GONG_ACCESS_KEY": "key",
    "GONG_ACCESS_KEY_SECRET": "secret",
    "GONG_FLOW_ID": "100",
    "SLACK_INCOMING_WEBHOOK_URL": "",
    "SLACK_BOT_TOKEN": "",
    "SLACK_SIGNING_SECRET": "",
    "SLACK_APPROVAL_CHANNEL_ID": "",
    "PORT": "8000",
    "LOG_LEVEL": "info",
}
os.environ.update(TEST_ENV)


@pytest.fixture(scope="session")
def _test_schema():
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("needs Postgres: set TEST_DATABASE_URL")
    name = f"abm_test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute(f"CREATE SCHEMA {name}")
    yield psycopg.conninfo.make_conninfo(url, options=f"-csearch_path={name}")
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute(f"DROP SCHEMA {name} CASCADE")


@pytest.fixture
def pg(_test_schema, monkeypatch):
    """The real schema in a real Postgres, emptied for each test. Returns a query function."""
    from app import db, migrate

    monkeypatch.setattr(db.settings, "database_url", _test_schema)
    migrate.main()

    def query(sql: str, *params) -> list[dict]:
        with db.get_conn() as conn:
            cur = conn.execute(sql, params)
            return cur.fetchall() if cur.description else []

    query("TRUNCATE drafts CASCADE")
    return query


class FakeGong:
    """Answers like Gong's documented API. Change the attributes to make it misbehave."""

    def __init__(self):
        self.requests: list[tuple[str, dict]] = []
        self.steps = [
            {"stepOrder": n, "action": "AUTO_SEND_EMAIL", "isReply": False} for n in (1, 2, 3, 4)
        ]
        self.assign = lambda body: httpx.Response(
            200,
            json={
                "prospectsAssigned": [
                    {
                        "crmProspectId": body["crmProspectsIds"][0],
                        "flowInstanceId": "900",
                        "flowInstanceStatus": "Running",
                    }
                ],
                "prospectsNotAssigned": [],
            },
        )

    @property
    def enrollments(self) -> list[dict]:
        return [body for path, body in self.requests if path.endswith("/assign")]

    def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        self.requests.append((request.url.path, body))
        if request.url.path == "/v2/flows/steps":
            return httpx.Response(200, json={"flows": [{"id": "100", "steps": self.steps}]})
        if request.url.path == "/v2/flows/prospects/assign":
            return self.assign(body)
        return httpx.Response(404, text="no such endpoint")


@pytest.fixture
def fake_gong(monkeypatch) -> FakeGong:
    from app import gong

    fake, real = FakeGong(), httpx.Client
    monkeypatch.setattr(
        gong.httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(fake), **kw)
    )
    return fake


@pytest.fixture
def sample_clay_payload() -> dict:
    return {
        "prospect": {
            "first_name": "Ada",
            "last_name": "Lovelace",
            "email": "ada@example.com",
            "linkedin_url": "https://linkedin.com/in/adalovelace",
            "title": "VP Engineering",
            "crm_id": "crm-1",
        },
        "signal": {
            "type": "hiring_intelligence",
            "detected_at": "2026-05-15T12:00:00Z",
            "context": {
                "roles": [
                    {
                        "title": "Director of Growth",
                        "department": "Marketing",
                        "seniority": "Director",
                        "posted_date": "2026-05-12",
                        "status": "open",
                    }
                ],
                "hiring_velocity": "single_role",
                "total_open_roles": 1,
            },
        },
        "company": {
            "name": "Analytic Engine Inc",
            "domain": "analytic-engine.example",
            "industry": "B2B SaaS",
            "employee_count": 250,
        },
        "assigned_sdr": "rep@example.com",
    }


@pytest.fixture
def fake_generated_draft() -> dict:
    return {
        "signal_summary": "Analytic Engine is hiring a Director of Growth — fresh mandate window.",
        "email_sequence": [
            {
                "subject": "Director of Growth at Analytic Engine",
                "body": "Hi Ada, ...",
                "send_after_days": 0,
            },
            {"subject": "Re: Director of Growth", "body": "Following up...", "send_after_days": 2},
            {"subject": "One more thought", "body": "...", "send_after_days": 4},
            {"subject": "Closing out", "body": "...", "send_after_days": 7},
        ],
        "call_hook": "Hi Ada, saw you're hiring a Director of Growth...",
        "linkedin_connection": "Saw the Director of Growth opening...",
        "linkedin_inmail": "Hi Ada, ...",
    }


@pytest.fixture
def mock_db(monkeypatch):
    """Replace db functions with mocks that record calls."""
    from app import db as db_module

    fake_insert = MagicMock(return_value="00000000-0000-0000-0000-000000000001")
    monkeypatch.setattr(db_module, "insert_draft", fake_insert)
    monkeypatch.setattr(db_module, "get_draft_by_key", lambda key: None)
    return {"insert_draft": fake_insert}


@pytest.fixture
def mock_gemini(monkeypatch, fake_generated_draft):
    """Replace gemini.generate_draft with a mock that returns a canned draft."""
    from app import gemini as gemini_module
    from app.schemas import GeneratedDraft

    fake = MagicMock(return_value=GeneratedDraft(**fake_generated_draft))
    monkeypatch.setattr(gemini_module, "generate_draft", fake)
    # Also patch it where routes/clay.py imports it from
    import app.routes.clay as clay_route

    monkeypatch.setattr(clay_route.gemini, "generate_draft", fake)
    return fake
