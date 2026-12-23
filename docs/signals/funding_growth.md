# Signal: Funding & Growth

## What this signal means

The prospect company has raised new capital, announced a major customer win, or shown other "we have new money / new mandate" indicators. New funding usually means a 30-60 day window before they go on a hiring + spending spree — getting on their evaluation list before the budget is allocated matters.

## Expected `signal.context` fields from Clay

- `funding_round` (string) — `seed` / `series_a` / `series_b` / `series_c` / `growth` / `pe`
- `amount_raised` (number, USD)
- `funding_date` (ISO date)
- `lead_investor` (string)
- `participating_investors` (array of strings)
- `total_raised_to_date` (number, USD)
- `valuation` (number, USD, optional)
- `stated_use_case` (string) — what the founders said the money is for, e.g. "scaling go-to-market"
- `headcount_change_announced` (integer, optional)

## Outreach guidance for Gemini

### Hooks that work
*(TODO: reference the stated_use_case directly; tie Northwind to the specific GTM bet they announced; use the funding announcement as the recency hook, not as flattery)*

### Hooks to avoid
*(TODO: don't congratulate the funding — feels like every other vendor email; don't presume to know how they'll spend it; don't quote the valuation back to them)*

### Proof points to reference
*(TODO: post-Series-A/B companies Northwind helped scale, with specific milestones)*

### Tone
*(TODO: curious — they don't fully know what they need yet either)*

## Sample (good) opener
*(TODO)*

## Sample (bad) opener
*(TODO)*
