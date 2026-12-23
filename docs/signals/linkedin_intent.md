# Signal: LinkedIn Intent

## What this signal means

The prospect (or someone in their company) has posted, commented, or otherwise broadcast content on LinkedIn that signals buying intent or category-relevant pain. Could be a "we're hiring an X" post, a complaint about an existing tool, a thought-leadership piece on growth/marketing, or engagement with competitor content.

## Expected `signal.context` fields from Clay

- `post_content` (string) — the actual post text
- `post_url` (string)
- `platform` — `linkedin` (always for this signal type, but kept for future)
- `author_name` (string)
- `author_title` (string)
- `post_date` (ISO date)
- `sentiment` — `positive` / `negative` / `neutral` / `frustrated`
- `topics` (array of strings) — e.g. `["retargeting", "attribution"]`
- `engagement_stats` (object) — `{ "likes": N, "comments": N, "reposts": N }`
- `competitor_mentions` (array of strings, optional)
- `bio_intent_level` — `high` / `medium` / `low` / `unknown` — from their LinkedIn bio
- `engagement_with_northwind_content` (boolean) — have they liked/commented on Northwind posts?
- `following_status` (boolean) — do they follow Northwind?
- `job_change_signals` (boolean) — bio hints at imminent change

## Outreach guidance for Gemini

### Hooks that work
*(TODO: reference the post substantively — quote a phrase, respond to the idea, not "saw your post"; if negative sentiment about a competitor, lead with empathy, not a pitch)*

### Hooks to avoid
*(TODO: don't say "saw your post and thought of Northwind"; don't praise the post if it's not praiseworthy; don't pitch in email 1 if sentiment was frustrated — they want to vent first)*

### Proof points to reference
*(TODO)*

### Tone
*(TODO: conversational — LinkedIn signals are inherently public/social, so the email can be too)*

## Sample (good) opener
*(TODO)*

## Sample (bad) opener
*(TODO)*
