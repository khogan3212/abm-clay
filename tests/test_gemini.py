"""The prompt that is sent, and the checks on what comes back."""

import copy
import json

import httpx
import pytest
from pydantic import ValidationError

from app import gemini
from app.schemas import ClayPayload, GeneratedDraft


@pytest.fixture
def fake_gemini(monkeypatch):
    """Answers with each draft in turn and keeps the requests."""
    real, answers, sent = httpx.Client, [], []

    def reply(request):
        sent.append(json.loads(request.content))
        text = json.dumps(answers.pop(0))
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": text}]}}]})

    monkeypatch.setattr(
        gemini.httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(reply))
    )
    return answers, sent


def test_the_length_and_sequence_rules_are_sent(
    fake_gemini, sample_clay_payload, fake_generated_draft
):
    answers, sent = fake_gemini
    answers.append(fake_generated_draft)
    gemini.generate_draft(ClayPayload(**sample_clay_payload))
    system = sent[0]["systemInstruction"]["parts"][0]["text"]
    for rule in ("under 90 words", "under 280 characters", "exactly 4 emails", "soft breakup"):
        assert rule in system


def _with(draft, **changes):
    return {**copy.deepcopy(draft), **changes}


def test_drafts_that_break_the_schema_are_refused(fake_generated_draft):
    emails = fake_generated_draft["email_sequence"]
    blank = [{"subject": " ", "body": "x"}, *emails[1:]]
    for bad in (
        _with(fake_generated_draft, email_sequence=emails[:1]),
        _with(fake_generated_draft, email_sequence=emails + emails[:1]),
        _with(fake_generated_draft, email_sequence=blank),
        _with(fake_generated_draft, linkedin_connection="x" * 281),
    ):
        with pytest.raises(ValidationError):
            GeneratedDraft(**bad)


def test_a_bad_reply_gets_one_more_try(fake_gemini, sample_clay_payload, fake_generated_draft):
    answers, sent = fake_gemini
    short = _with(fake_generated_draft, email_sequence=[])
    payload = ClayPayload(**sample_clay_payload)

    answers.extend([short, fake_generated_draft])
    assert len(gemini.generate_draft(payload).email_sequence) == 4

    answers.extend([short, short])
    with pytest.raises(ValidationError):
        gemini.generate_draft(payload)
    assert len(sent) == 4
