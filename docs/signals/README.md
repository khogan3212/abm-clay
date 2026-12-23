# Signal Context Library

Per-signal guidance that informs how Gemini writes outreach. Each MD file is the source of truth for one signal type. `app/signals.py` loads the "Outreach guidance for Gemini" section of each file and adds it to the prompt.

## File structure

Each signal file follows the same shape:

```markdown
# Signal: <Name>

## What this signal means
Plain-English description of what the signal indicates about the prospect's
buying intent or organizational state. The "why does this matter" framing.

## Expected `signal.context` fields from Clay
Bullet list of fields Clay will include in the payload's `signal.context`
object. Format: `field_name (type) — what it tells us`.

## Outreach guidance for Gemini

### Hooks that work
What angles consistently land for this signal. The opener pattern that makes
the email feel uniquely relevant.

### Hooks to avoid
Tropes that make the email feel generic or that misread the signal.

### Proof points to reference
Specific case studies, numbers, or Northwind capabilities Gemini can cite. Only
real ones — fabrication is the #1 thing to avoid.

### Tone
Adjustments to the default voice for this signal (e.g. "more curious than
declarative for funding signals — they don't know what they need yet").

## Sample (good) opener
> Example of a strong opener for this signal.

## Sample (bad) opener
> Example of a weak opener, with annotation explaining why.
```

## Signal types (13)

Each maps to a slug used as both the `signal.type` value in Clay payloads and the MD filename.

| Slug | File | Status |
|---|---|---|
| `pixel_intent` | [pixel_intent.md](pixel_intent.md) | stub |
| `competitive_displacement` | [competitive_displacement.md](competitive_displacement.md) | stub |
| `website_engagement` | [website_engagement.md](website_engagement.md) | stub |
| `account_relationship_history` | [account_relationship_history.md](account_relationship_history.md) | stub |
| `closed_lost_intelligence` | [closed_lost_intelligence.md](closed_lost_intelligence.md) | stub |
| `champion_job_change` | [champion_job_change.md](champion_job_change.md) | stub |
| `hiring_intelligence` | [hiring_intelligence.md](hiring_intelligence.md) | **fully fleshed (canonical template)** |
| `funding_growth` | [funding_growth.md](funding_growth.md) | stub |
| `media_spend_activity` | [media_spend_activity.md](media_spend_activity.md) | stub |
| `linkedin_intent` | [linkedin_intent.md](linkedin_intent.md) | stub |
| `event_conference` | [event_conference.md](event_conference.md) | stub |
| `new_hire_decision_maker` | [new_hire_decision_maker.md](new_hire_decision_maker.md) | stub |
| `lookalike_match` | [lookalike_match.md](lookalike_match.md) | stub |

## How to fill in a stub

1. Use `hiring_intelligence.md` as the reference — it's the example.
2. Fill in **Hooks that work**, **Hooks to avoid**, **Proof points**, and at least one **sample opener** (good + bad).
   Any `*(TODO ...)*` note you leave is kept out of the prompt.
3. Restart the service so it loads the new text.
4. Test by curling a payload with that `signal.type` and reviewing the Gemini output. Iterate.

## Multi-signal future state

Today the schema assumes one `signal.type` per Clay payload. In reality a prospect often has multiple active signals simultaneously (e.g. `hiring_intelligence` + `funding_growth` + `linkedin_intent`). When that's worth modeling:

1. Change the Clay payload to send `signals: [{type, context}, ...]` instead of a single `signal`.
2. `app/gemini.py` concatenates the contexts for all active signals.
3. Add a `signal_summary` section to the prompt that asks Gemini to weight the signals and lead with the strongest.

For now: pick the most recent / highest-confidence signal and send that as the singular `signal`.
