# Signal: Closed Lost Intelligence

## What this signal means

A deal that previously progressed and was lost — different from "never engaged." We have detail on what they evaluated, why they chose someone else (or chose nothing), and how far they got. Re-engagement is timed against either the loss anniversary (when their chosen vendor's contract renews) or a trigger event that revisits the original objection.

## Expected `signal.context` fields from Clay

- `closed_lost_date` (ISO date)
- `days_since_lost` (integer)
- `primary_reason` (string) — `price` / `timing` / `feature_gap` / `chose_competitor` / `internal_priority_shift` / `other`
- `detailed_notes` (string) — free-form context from CRM
- `competing_vendor` (string, optional) — who they chose instead
- `deal_size` (number, USD)
- `last_contact_info` (object) — `name`, `title`, `email`, `last_contacted_date`
- `stage_reached` (string) — `qualification` / `demo` / `proposal` / `negotiation` / `verbal_yes_then_no`
- `product_interest` (array) — which Northwind modules they were evaluating

## Outreach guidance for Gemini

### Hooks that work
*(TODO: reference the specific reason in a way that shows you respect why they made the decision; if competing_vendor + ~12 months since loss, lean into renewal timing)*

### Hooks to avoid
*(TODO: don't relitigate; don't pretend the loss didn't happen; don't lead with "circling back" — lazy)*

### Proof points to reference
*(TODO: what changed since their closed_lost_date that addresses primary_reason)*

### Tone
*(TODO: confident, not apologetic)*

## Sample (good) opener
*(TODO)*

## Sample (bad) opener
*(TODO)*
