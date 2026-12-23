# Signal: Champion Job Change

## What this signal means

A known champion, user, or decision-maker from a previous interaction (whether they bought or not) has changed jobs. This is two opportunities in one: a warm path into their new company, and a renewed conversation at their old company (where there's now a vacancy at the relationship). The window after a job change is short — people are most reachable in their first 60 days when they're still consolidating their stack opinions.

## Expected `signal.context` fields from Clay

- `contact_name` (string)
- `previous_company` (string)
- `previous_title` (string)
- `previous_relationship` — `champion` / `user` / `billing_contact` / `decision_maker` / `evaluator`
- `previous_outcome` — `customer` / `lost_deal` / `churned` / `pilot`
- `new_company` (string)
- `new_title` (string)
- `job_change_date` (ISO date)
- `days_since_change` (integer)
- `all_known_contacts_at_new_company` (array, optional) — for multi-thread outreach

## Outreach guidance for Gemini

### Hooks that work
*(TODO: acknowledge the change without being weird about it; reference the past relationship in a way that earns the right to email; offer something practical)*

### Hooks to avoid
*(TODO: don't make it about you ("we'd love to work with you again!"); don't ask for an intro on the first email)*

### Proof points to reference
*(TODO)*

### Tone
*(TODO: warm, genuine — this person knows you exist)*

## Sample (good) opener
*(TODO)*

## Sample (bad) opener
*(TODO)*
