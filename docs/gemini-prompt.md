# Gemini Prompt — Signal → Outreach Draft

**Version:** v1 (2026-05-15)
**Model:** `gemini-2.5-flash`. Set `GEMINI_MODEL` to change it, and test again if you do.
**Output mode:** `responseMimeType: application/json` + `responseSchema` (see schema below)

The prompt is the *only* knob between the Clay signal and what the reviewer sees. Treat it like product code — version it and change it deliberately.

---

## System instruction

The text is `SYSTEM_INSTRUCTION` in [`app/gemini.py`](../app/gemini.py), so there is one copy to change. It sets the length limits, the role of each of the 4 emails, and the ban on invented facts.

The code enforces two of those rules: exactly 4 emails with a subject and a body, and a LinkedIn note of at most 280 characters. A reply that breaks them gets one more try, then the request fails with 502. The other limits are only asked for in the prompt, so the reviewer should check them.

## User-message template

`app/gemini.py` sends this as the user content, after the signal's guidance, with `{{...}}` replaced from the Clay payload:

```
SIGNAL TYPE: {{signal.type}}
SIGNAL DETECTED: {{signal.detected_at}}
SIGNAL CONTEXT: {{signal.context as JSON}}

PROSPECT:
- Name: {{prospect.first_name}} {{prospect.last_name}}
- Title: {{prospect.title}}
- Email: {{prospect.email}}
- LinkedIn: {{prospect.linkedin_url}}

COMPANY:
- Name: {{company.name}}
- Domain: {{company.domain}}
- Industry: {{company.industry}}
- Employee count: {{company.employee_count}}

Produce a JSON object matching the response schema. signal_summary is a 2-sentence brief for the SDR.
```

---

## Response schema

Sent as `generationConfig.responseSchema`. `app/schemas.py` checks the reply again.

```json
{
  "type": "object",
  "required": ["signal_summary", "email_sequence", "call_hook", "linkedin_connection", "linkedin_inmail"],
  "properties": {
    "signal_summary": { "type": "string" },
    "email_sequence": {
      "type": "array",
      "minItems": 4,
      "maxItems": 4,
      "items": {
        "type": "object",
        "required": ["subject", "body"],
        "properties": {
          "subject": { "type": "string" },
          "body": { "type": "string" },
          "send_after_days": { "type": "integer", "minimum": 0 }
        }
      }
    },
    "call_hook": { "type": "string" },
    "linkedin_connection": { "type": "string" },
    "linkedin_inmail": { "type": "string" }
  }
}
```

---

## Gemini API call (reference)

The service calls:

```
POST https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent
x-goog-api-key: {{GEMINI_API_KEY}}
Content-Type: application/json

{
  "systemInstruction": { "parts": [{ "text": "<system instruction from above>" }] },
  "contents": [{ "role": "user", "parts": [{ "text": "<user-message template, filled in>" }] }],
  "generationConfig": {
    "responseMimeType": "application/json",
    "responseSchema": { ... see above ... },
    "temperature": 0.7
  }
}
```

The actual content lives at `response.candidates[0].content.parts[0].text` and is a JSON-encoded string.

---

## Tuning notes (manual — auto-tuning is v2)

- If openers feel generic, lower `temperature` to 0.5 and add 2–3 few-shot examples (good signal → good opener) to the system instruction.
- If signal types drift apart enough that one prompt can't serve all, branch the prompt per signal type in `app/gemini.py`. Keep the schema identical so downstream code doesn't change.
- Not built yet: storing the prompt version with each draft, to compare outcomes between versions.
