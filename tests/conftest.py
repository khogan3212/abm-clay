"""Test fixtures. Keep tests hermetic — no real Postgres, no real Gemini, no real Slack."""

import os
from unittest.mock import MagicMock

import pytest

# Set required env vars BEFORE any app imports so Settings() validates
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")
os.environ.setdefault("GEMINI_API_KEY", "test-key")


@pytest.fixture
def sample_clay_payload() -> dict:
    return {
        "prospect": {
            "first_name": "Ada",
            "last_name": "Lovelace",
            "email": "ada@example.com",
            "linkedin_url": "https://linkedin.com/in/adalovelace",
            "title": "VP Engineering",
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
