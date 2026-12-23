"""The Gong client against a fake that follows Gong's public API reference."""

import base64

import httpx
import pytest

from app import gong
from app.schemas import GeneratedDraft


@pytest.fixture
def enroll(fake_gong, fake_generated_draft):
    draft = GeneratedDraft(**fake_generated_draft)
    return lambda: gong.enroll_prospect("crm-1", draft, "rep@example.com", "100")


def test_enrolls_with_the_copy_in_one_request(fake_gong, enroll):
    assert enroll() == {"flow_instance_id": "900", "flow_instance_status": "Running"}
    assert [path for path, _ in fake_gong.requests] == [
        "/v2/flows/steps",
        "/v2/flows/prospects/assign",
    ]
    body = fake_gong.enrollments[0]
    steps = body.pop("overrides")["steps"]
    assert body == {
        "crmProspectsIds": ["crm-1"],
        "flowId": "100",
        "flowInstanceOwnerEmail": "rep@example.com",
    }
    assert [s["number"] for s in steps] == [1, 2, 3, 4]
    assert steps[0]["subject"] == "Director of Growth at Analytic Engine"


def test_signs_in_with_the_key_pair():
    with gong._client() as client:
        request = next(client.auth.auth_flow(client.build_request("GET", "/")))
    expected = base64.b64encode(b"key:secret").decode()
    assert request.headers["Authorization"] == f"Basic {expected}"


def test_copy_goes_to_the_email_steps_as_html(fake_gong, fake_generated_draft):
    fake_gong.steps = [
        {"stepOrder": 5, "action": "SEND_EMAIL", "isReply": True},
        {"stepOrder": 1, "action": "AUTO_SEND_EMAIL", "isReply": False},
        {"stepOrder": 2, "action": "CALL"},
        {"stepOrder": 3, "action": "AUTO_SEND_EMAIL", "isReply": False},
        {"stepOrder": 4, "action": "SEND_EMAIL", "isReply": False},
    ]
    fake_generated_draft["email_sequence"][0]["body"] = "Is R&D < sales?\n\nAda"
    draft = GeneratedDraft(**fake_generated_draft)
    gong.enroll_prospect("crm-1", draft, "rep@example.com", "100")
    steps = fake_gong.enrollments[0]["overrides"]["steps"]
    assert [s["number"] for s in steps] == [1, 3, 4, 5]
    assert steps[0]["body"] == "<div>Is R&amp;D &lt; sales?<br><br>Ada</div>"
    assert "subject" not in steps[3]  # Gong refuses a subject on a reply step


@pytest.mark.parametrize("count", [0, 3, 5])
def test_refuses_a_flow_that_would_send_template_copy(fake_gong, enroll, count):
    fake_gong.steps = [
        {"stepOrder": n + 1, "action": "AUTO_SEND_EMAIL", "isReply": False} for n in range(count)
    ]
    with pytest.raises(gong.GongError, match=f"{count} email steps"):
        enroll()
    assert fake_gong.enrollments == []


def _fail(error):
    def answer(body):
        raise error("no")

    return answer


SKIPPED = {
    "prospectsAssigned": [],
    "prospectsNotAssigned": [
        {"crmProspectId": "crm-1", "errorCode": "InvalidState", "errorMessage": "already in flow"}
    ],
}


@pytest.mark.parametrize(
    "answer",
    [
        lambda body: httpx.Response(403, text="no license"),
        lambda body: httpx.Response(429, text="slow down"),
        lambda body: httpx.Response(200, json=SKIPPED),
        _fail(httpx.ConnectError),
        _fail(httpx.ConnectTimeout),
    ],
)
def test_not_enrolled(fake_gong, enroll, answer):
    fake_gong.assign = answer
    with pytest.raises(gong.GongError):
        enroll()


@pytest.mark.parametrize(
    "answer",
    [
        lambda body: httpx.Response(500, text="oops"),
        lambda body: httpx.Response(200, text="<html>"),
        lambda body: httpx.Response(200, json={}),
        lambda body: httpx.Response(200, json=[]),
        _fail(httpx.ReadTimeout),
        _fail(httpx.RemoteProtocolError),
    ],
)
def test_unknown_outcome(fake_gong, enroll, answer):
    fake_gong.assign = answer
    with pytest.raises(gong.GongUnknown):
        enroll()


def test_unreadable_flow_is_a_safe_failure(fake_gong, fake_generated_draft):
    draft = GeneratedDraft(**fake_generated_draft)
    with pytest.raises(gong.GongError, match="could not read flow 555"):
        gong.enroll_prospect("crm-1", draft, "rep@example.com", "555")
    assert fake_gong.enrollments == []
