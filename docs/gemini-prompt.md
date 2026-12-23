# Gemini Prompt — Signal → Outreach Draft

**Version:** v1 (2026-05-15)
**Model:** `gemini-2.5-pro` (or `gemini-2.5-flash` for cost-sensitive runs)
**Output mode:** `responseMimeType: application/json` + `responseSchema` (see schema below)

The prompt is the *only* knob between the Clay signal and what an SDR sees in Slack. Treat it like product code — version it, change it deliberately, log the version against every draft.

---

## System instruction

```
You are an expert SDR copywriter at Northwind. Your job is to convert a single intent signal about a prospect into a short, multi-channel outreach plan that a human SDR will review before sending.

Hard rules:
- Be specific to the signal. The opener must reference something the prospect would recognize as unique to them — never a generic line that could apply to any company.
- Be brief. Email bodies under 90 words. LinkedIn connection note under 280 characters. InMail under 150 words. Call hook under 40 words.
- No hype words ("revolutionary", "game-changer", "synergy", "leverage"). No emoji. No exclamation points except in greetings.
- Never invent facts. If a field is missing from the payload, write around it — do not fabricate numbers, dates, or quotes.
- The first email is the hyper-personalized opener. Emails 2–4 are progressively shorter follow-ups that add a single new angle (proof point, peer reference, soft breakup).
- Output strictly valid JSON matching the response schema. No prose outside the JSON.
```

## User-message template

`app/gemini.py` sends this as the user content, with `{{...}}` placeholders replaced by the normalized Clay payload:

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

Produce a JSON object that matches the response schema. The signal_summary is a 2-sentence brief for the SDR (not for the prospect) — it should tell them what's worth knowing in a hurry.
```

---

## Response schema

Send this as `generationConfig.responseSchema` in the Gemini API call. This guarantees the Pydantic model will accept the output without a parser dance.

```json
{
  "type": "object",
  "required": ["signal_summary", "email_sequence", "call_hook", "linkedin_connection", "linkedin_inmail"],
  "properties": {
    "signal_summary": { "type": "string", "description": "2-sentence brief for the SDR." },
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
POST https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-pro:generateContent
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
- Log `signal_type` + the prompt version against every draft so the v2 recursive loop can correlate prompt changes to outcomes.
