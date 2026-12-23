# Signal: Event & Conference

## What this signal means

The prospect attended (or registered for) a conference, visited a Northwind booth, attended a session, or otherwise crossed the brand at a real-world or virtual event. Highest-trust outreach moment outside of an inbound — they self-selected into a category-relevant gathering.

## Expected `signal.context` fields from Clay

- `event_type` — `booth_visit` / `attendee` / `session_attendee` / `registered_no_attend` / `speaker`
- `event_name` (string) — e.g. "SaaStr Annual 2024"
- `event_date` (ISO date)
- `months_ago` (integer) — convenience field for the prompt
- `upcoming_attendance` (array of objects, optional) — events they've registered for in the future, each `{name, date}`
- `notes` (string, optional) — booth-conversation notes if captured

## Outreach guidance for Gemini

### Hooks that work
*(TODO: reference the event by name and a specific aspect of it — a session, a theme; if recent booth visit, mention the conversation if notes are present; if upcoming attendance, offer to meet there)*

### Hooks to avoid
*(TODO: don't say "hope you enjoyed the event" — generic; don't reference the booth visit if you weren't there — they'll wonder who's writing)*

### Proof points to reference
*(TODO)*

### Tone
*(TODO: peer — you were at the same place they were)*

## Sample (good) opener
*(TODO)*

## Sample (bad) opener
*(TODO)*
