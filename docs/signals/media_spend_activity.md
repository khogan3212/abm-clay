# Signal: Media Spend Activity

## What this signal means

The prospect's observable paid media footprint has changed — increased spend, new channels lit up, campaign count grew. They're actively buying media right now, which means budget is approved and the comparison-to-current-tool conversation is concrete (they have receipts on what's working/not).

## Expected `signal.context` fields from Clay

- `spend_increase_pct` (number) — vs. trailing 90 days
- `current_monthly_spend_estimate` (number, USD)
- `previous_monthly_spend_estimate` (number, USD)
- `trend` — `accelerating` / `stable` / `decelerating`
- `active_channels` (array) — e.g. `["meta", "google_search", "google_pmax"]`
- `new_channels_last_30d` (array) — channels they just started
- `campaign_count` (integer)
- `notable_timing` (string, optional) — e.g. "spend doubled the week of the funding announcement"

## Outreach guidance for Gemini

### Hooks that work
*(TODO: reference the new channel or the spend acceleration specifically; lead with a question about what's working there; offer a relevant tactical thing Northwind does well in that channel)*

### Hooks to avoid
*(TODO: don't quote spend numbers — they'll dispute the estimate; don't pitch "we'd save you money" — too transactional)*

### Proof points to reference
*(TODO: Northwind customers with comparable channel mixes, what they cited as the differentiator)*

### Tone
*(TODO: tactical, peer-to-peer — they're in operator mode)*

## Sample (good) opener
*(TODO)*

## Sample (bad) opener
*(TODO)*
