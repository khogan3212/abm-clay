# Signal: Account Relationship History

## What this signal means

The prospect company is a former Northwind customer who churned. Win-back outreach has a different physics than net-new: they already know the product, so re-engagement isn't about education — it's about acknowledging what didn't work and what's changed since.

## Expected `signal.context` fields from Clay

- `previous_customer_status` — `churned` / `lapsed` / `paused`
- `churn_date` (ISO date)
- `churn_reason` (string) — captured at offboarding
- `last_active_date` (ISO date)
- `lifetime_value` (number, USD)
- `products_used` (array of strings) — which Northwind modules they had
- `tenure_months` (integer) — how long they were a customer
- `win_back_eligibility` (string) — `eligible` / `restricted` / `do_not_contact`

## Outreach guidance for Gemini

### Hooks that work
*(TODO: lead with humility — acknowledge they left, briefly state what's changed; if churn_reason is fixable today, reference the specific fix)*

### Hooks to avoid
*(TODO: don't pretend they weren't a customer; don't push features that didn't exist when they churned without saying they're new; don't ignore the churn_reason)*

### Proof points to reference
*(TODO: roadmap items shipped since their churn_date, other win-back customers)*

### Tone
*(TODO)*

## Sample (good) opener
*(TODO)*

## Sample (bad) opener
*(TODO)*
