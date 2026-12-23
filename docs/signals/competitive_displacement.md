# Signal: Competitive Displacement

## What this signal means

The prospect is running a competitor's pixel/tool (e.g. Criteo, Northwind competitor, retargeting platform X), with hints that the relationship may be ending — renewal approaching, recent setup changes, public complaints, or churn signals. These are the most surgical outreach moments because the prospect already understands the category and you're racing to be the alternative they evaluate.

## Expected `signal.context` fields from Clay

- `competitor_name` (string) — which competitor's pixel is detected
- `competitor_pixel_status` — `active` / `inactive` / `recently_removed`
- `competitor_install_date` (ISO date)
- `renewal_estimate` (ISO date, optional) — when their contract likely renews
- `recent_changes` (array of strings) — observed changes to their tag stack
- `public_dissatisfaction_signals` (array) — tweets, G2/Reddit complaints, etc., each with `source`, `date`, `quote`

## Outreach guidance for Gemini

### Hooks that work
*(TODO: fill in — likely: reference renewal timing, acknowledge the competitor by name without trashing them, lead with what's different about Northwind specifically)*

### Hooks to avoid
*(TODO: fill in — DON'T trash-talk the competitor; DON'T claim insider knowledge they didn't share; DON'T quote dissatisfaction signals back to them — feels stalkerish)*

### Proof points to reference
*(TODO: Northwind customers who switched from this specific competitor + what they cited)*

### Tone
*(TODO)*

## Sample (good) opener
*(TODO)*

## Sample (bad) opener
*(TODO)*
