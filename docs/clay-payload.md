# Clay Webhook Payload Contract

`POST /clay-signal` expects Clay to POST a JSON body matching this shape. Clay's "HTTP API" enrichment / "Send Webhook" action lets you template the body row-by-row.

## Required structure

```json
{
  "prospect": {
    "first_name": "Ada",
    "last_name": "Lovelace",
    "email": "ada@example.com",
    "linkedin_url": "https://linkedin.com/in/adalovelace",
    "phone": "+1-555-0100",
    "title": "VP Engineering"
  },
  "signal": {
    "type": "hiring_intelligence",
    "detected_at": "2026-05-15T12:00:00Z",
    "context": {
      "role": "Director of Growth",
      "posted_days_ago": 3
    }
  },
  "company": {
    "name": "Analytic Engine Inc",
    "domain": "analytic-engine.example",
    "industry": "B2B SaaS",
    "employee_count": 250
  },
  "assigned_sdr": "rep@example.com"
}
```

## Field rules

| Field | Required | Notes |
|---|---|---|
| `prospect.first_name` | yes | |
| `prospect.last_name` | yes | |
| `prospect.email` | yes | Used as the primary identifier downstream. |
| `prospect.linkedin_url` | recommended | Required by Gong if you want LinkedIn steps to send. |
| `prospect.phone` | optional | Required by Gong if you want call steps to dial. |
| `prospect.title` | recommended | The prompt leans on this. |
| `signal.type` | yes | One of the 13 signal types — use a stable snake_case slug (e.g. `hiring_intelligence`, `pixel_intent`, `champion_job_change`). |
| `signal.detected_at` | yes | ISO 8601 UTC. |
| `signal.context` | yes | Per-signal-type object with structured fields. **See [signals/](signals/) for the expected shape per signal type** — each MD file lists its own `signal.context` schema. |
| `company.name` | yes | |
| `company.domain` | recommended | |
| `company.industry` | optional | |
| `company.employee_count` | optional | Influences which case studies the prompt references. |
| `assigned_sdr` | optional v1 | The SDR email Slack will DM. If missing, falls back to the channel-wide post. |

## Signal type slugs (stable list)

Pick from this list when configuring Clay's "type" column. Each slug has a corresponding MD file in [signals/](signals/) defining its expected `signal.context` shape and outreach guidance.

| Slug | Context file |
|---|---|
| `pixel_intent` | [pixel_intent.md](signals/pixel_intent.md) |
| `competitive_displacement` | [competitive_displacement.md](signals/competitive_displacement.md) |
| `website_engagement` | [website_engagement.md](signals/website_engagement.md) |
| `account_relationship_history` | [account_relationship_history.md](signals/account_relationship_history.md) |
| `closed_lost_intelligence` | [closed_lost_intelligence.md](signals/closed_lost_intelligence.md) |
| `champion_job_change` | [champion_job_change.md](signals/champion_job_change.md) |
| `hiring_intelligence` | [hiring_intelligence.md](signals/hiring_intelligence.md) |
| `funding_growth` | [funding_growth.md](signals/funding_growth.md) |
| `media_spend_activity` | [media_spend_activity.md](signals/media_spend_activity.md) |
| `linkedin_intent` | [linkedin_intent.md](signals/linkedin_intent.md) |
| `event_conference` | [event_conference.md](signals/event_conference.md) |
| `new_hire_decision_maker` | [new_hire_decision_maker.md](signals/new_hire_decision_maker.md) |
| `lookalike_match` | [lookalike_match.md](signals/lookalike_match.md) |

Adding new ones is fine, but follow the pattern: create the MD file, document the `signal.context` shape, then restart the service.

## What the service does with it

`app/schemas.py` trims and lowercases `signal.type`, and turns `signal.context` into an object even if Clay sends it as a string. A missing or invalid required field returns HTTP 422.
