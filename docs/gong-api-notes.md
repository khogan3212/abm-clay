# Gong Engage API — Integration Notes

The three endpoints we use, in order, after an SDR clicks **Approve** in Slack.

> ⚠️ **Confirm access first.** The Gong Engage API is gated. Before turning on approvals, hit each endpoint with a known-good payload from your terminal. The most likely failure mode is `403` on `content-override` — test that one *first*, not last.

---

## 1. Create prospect

```
POST {{GONG_BASE_URL}}/v2/prospects
Authorization: Bearer {{GONG_API_KEY}}
Content-Type: application/json
```

```json
{
  "firstName": "Ada",
  "lastName": "Lovelace",
  "emailAddress": "ada@example.com",
  "linkedInUrl": "https://linkedin.com/in/adalovelace",
  "phoneNumbers": [{ "type": "WORK", "number": "+15550100" }],
  "title": "VP Engineering",
  "companyName": "Analytic Engine Inc"
}
```

Response: `{ "prospectId": "..." }` — capture this for the next two calls.

**Common errors:** `409 duplicate` if the prospect already exists; fall through to a `GET /v2/prospects?email=...` lookup if you see this.

---

## 2. Assign to flow

```
POST {{GONG_BASE_URL}}/v2/flows/prospects/assign
```

```json
{
  "flowId": "{{TARGET_FLOW_ID}}",
  "prospectIds": ["<from step 1>"],
  "ownerEmail": "rep@example.com"
}
```

Skipping this step (for the **Edit** branch) leaves the prospect in Gong unassigned — they'll appear in the owner's "Prospects" view but won't auto-send.

---

## 3. Content overrides (per step)

This is the API call that injects the Gemini-generated copy into the actual flow steps.

```
PUT {{GONG_BASE_URL}}/v2/flows/prospects/content-override
```

```json
{
  "flowId": "{{TARGET_FLOW_ID}}",
  "prospectId": "<from step 1>",
  "overrides": [
    { "stepIndex": 1, "subject": "...", "body": "..." },
    { "stepIndex": 2, "subject": "...", "body": "..." },
    { "stepIndex": 3, "subject": "...", "body": "..." },
    { "stepIndex": 4, "subject": "...", "body": "..." }
  ]
}
```

**Gotchas:**
- `stepIndex` is 1-based in most Gong responses but check your tenant — `app/gong.py` assumes it.
- If the flow has a LinkedIn or call step, Gong expects different fields (`note`, `script`) instead of `subject`/`body`. The client needs a per-step-type mapper before this call.
- Overrides are silently ignored if the step type doesn't match — log the response and check for `appliedOverrides` count.

---

## Test plan (run before turning on approvals)

```bash
# 1. Create a test prospect (use a dev email)
curl -X POST "$GONG_BASE_URL/v2/prospects" \
  -H "Authorization: Bearer $GONG_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"firstName":"Test","lastName":"Prospect","emailAddress":"test@example.com"}'

# 2. Assign — replace IDs from response and your flow
curl -X POST "$GONG_BASE_URL/v2/flows/prospects/assign" \
  -H "Authorization: Bearer $GONG_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"flowId":"<id>","prospectIds":["<id>"],"ownerEmail":"rep@example.com"}'

# 3. Override step 1 only
curl -X PUT "$GONG_BASE_URL/v2/flows/prospects/content-override" \
  -H "Authorization: Bearer $GONG_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"flowId":"<id>","prospectId":"<id>","overrides":[{"stepIndex":1,"subject":"hello","body":"world"}]}'
```

If any of these `403` or `404`, stop and check API entitlements before building the rest.
