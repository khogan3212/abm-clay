# Signal: Website Engagement

## What this signal means

People from the prospect company have visited Northwind's site — pricing page, product pages, case studies. Multiple visitors from the same account in a short window is the classic "buying committee is researching" signal. Identified visitors (named) are gold; anonymous traffic from a known account is still useful.

## Expected `signal.context` fields from Clay

- `visit_dates` (array of ISO dates) — when visits happened
- `total_visits` (integer)
- `unique_visitors` (integer)
- `identified_visitors` (array) — each: `name`, `title`, `seniority`, `last_visit_date`
- `seniority_breakdown` (object) — e.g. `{ "IC": 2, "Director": 1, "VP": 1 }`
- `pages_viewed` (array of strings) — paths visited
- `avg_time_on_site` (integer seconds)
- `return_vs_new` (object) — `{ "returning": 3, "new": 2 }`
- `referral_source` (string) — search query, LinkedIn, paid, direct, etc.

## Outreach guidance for Gemini

### Hooks that work
*(TODO: lead with what they viewed without sounding like surveillance; reference the buying-committee pattern if multiple seniorities visited)*

### Hooks to avoid
*(TODO: don't say "I see you visited our pricing page" — too creepy; don't claim to know what they're looking for)*

### Proof points to reference
*(TODO)*

### Tone
*(TODO)*

## Sample (good) opener
*(TODO)*

## Sample (bad) opener
*(TODO)*
