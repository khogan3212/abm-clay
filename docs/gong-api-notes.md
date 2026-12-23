# Gong Engage API: integration notes

`app/gong.py` follows Gong's public API reference, read in December 2026. **It has never been run against a live Gong account.** Run the test plan below before turning on approvals.

- [Get flow details](https://help.gong.io/apidocs/get-flow-details)
- [Add prospects to a flow](https://help.gong.io/apidocs/assign-prospects-to-a-flow)

## Access

Each company has its own base URL, such as `https://us-12345.api.gong.io`. A Gong tech admin finds it on the API page in the admin settings and creates an access key and secret there. The client sends them as HTTP Basic auth.

The API adds people by their CRM contact or lead ID, so the prospect must already be in the CRM that Gong syncs with. This client does not create prospects. Clay sends the ID as `prospect.crm_id`.

## 1. Read the flow

```
POST {{GONG_BASE_URL}}/v2/flows/steps
{ "flowIds": ["{{GONG_FLOW_ID}}"] }
```

Each step has a `stepOrder`, an `action` and `isReply`. The client counts the steps that send email (`SEND_EMAIL`, `AUTO_SEND_EMAIL`). If the count is not exactly 4, it refuses to enroll, because a step without our copy would send the flow's own template.

Call, LinkedIn and custom steps keep the flow's own text. The generated call hook and LinkedIn copy are not sent to Gong.

## 2. Enroll, with the copy in the same request

```
POST {{GONG_BASE_URL}}/v2/flows/prospects/assign
```

```json
{
  "crmProspectsIds": ["<prospect.crm_id>"],
  "flowId": "{{GONG_FLOW_ID}}",
  "flowInstanceOwnerEmail": "rep@example.com",
  "overrides": {
    "steps": [
      { "number": 1, "subject": "...", "body": "<div>...</div>" }
    ]
  }
}
```

- `number` is the step's `stepOrder`. Gong answers 400 if it does not match a step.
- `body` is HTML. The client escapes the draft and turns line breaks into `<br>`.
- Gong refuses a `subject` on a reply step, so the client leaves it out there.
- A step override has a number, a subject and a body, and no delay. The draft's `send_after_days` is therefore not sent. The flow's own delays (`daysFromPreviousStep` in the first call) apply, so set them in Gong.
- `overrides` is in beta at Gong.

## What the answer means

| Gong's answer | The draft |
|---|---|
| Prospect listed in `prospectsAssigned` | `approved` |
| 4xx, or prospect listed in `prospectsNotAssigned`, or never connected | Goes back to waiting. The reason is in `last_error`. |
| Timeout after sending, 5xx, or an answer that makes no sense | `check_gong`. Blocked until a person calls `/resolve`. |

Two limits to know about:

- The answer does not list the overrides, so the client cannot confirm them afterwards. It relies on Gong's documented behavior and on the check in step 1. If somebody adds an email step between the two calls, that step would use the flow's text.
- `flowInstanceStatus: Pending` means Gong has not found the CRM ID yet. The draft counts as approved, and the status is in the response.

## Test plan (use a test contact and a test flow)

```bash
# 1. Read the flow. Expect 4 email steps.
curl -u "$GONG_ACCESS_KEY:$GONG_ACCESS_KEY_SECRET" "$GONG_BASE_URL/v2/flows/steps" \
  -H "Content-Type: application/json" \
  -d '{"flowIds":["<flow id>"]}'

# 2. Enroll a contact you own, with copy for step 1 only
curl -u "$GONG_ACCESS_KEY:$GONG_ACCESS_KEY_SECRET" "$GONG_BASE_URL/v2/flows/prospects/assign" \
  -H "Content-Type: application/json" \
  -d '{"crmProspectsIds":["<crm id>"],"flowId":"<flow id>","flowInstanceOwnerEmail":"<rep email>",
       "overrides":{"steps":[{"number":1,"subject":"hello","body":"<div>world</div>"}]}}'
```

Then open the contact's flow in Gong and check that step 1 shows the new copy.
