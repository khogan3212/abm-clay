# ABM Clay — Automated SDR Engine (Python service)

A working project with the company-specific parts replaced. Northwind, the people and the sample payloads are invented.

Converts Clay intent signals into Slack-reviewed, Gong-Engage-delivered outreach with a human in the loop. Single FastAPI service, Postgres-backed.

```
Clay ──▶ POST /clay-signal ──▶ validate ──▶ Gemini ──▶ Postgres (drafts) ──▶ Slack
                                                                              │
                                                                              ▼ SDR replies
                              POST /slack-events ◀────────────────────── Slack
                                       │
                                       ▼
                                  Gong Engage  +  Postgres (feedback)
```

## Repo layout

| Path | What |
|---|---|
| [`app/`](app/) | FastAPI service code (config, schemas, db, gemini, signals, routes). |
| [`app/main.py`](app/main.py) | App entrypoint — wires routes, health check, lifespan. |
| [`app/routes/clay.py`](app/routes/clay.py) | `POST /clay-signal` — the main intake endpoint. |
| [`app/gemini.py`](app/gemini.py) | Gemini API client + prompt builder. |
| [`app/signals.py`](app/signals.py) | Loads per-signal guidance from [docs/signals/*.md](docs/signals/). |
| [`tests/`](tests/) | pytest suite. Hermetic (mocks Gemini + DB). |
| [`docs/signals/`](docs/signals/) | Per-signal outreach guidance — source of truth, loaded by `app/signals.py`. |
| [`docs/postgres-setup.md`](docs/postgres-setup.md) | Render Postgres signup + schema SQL. |
| [`docs/clay-payload.md`](docs/clay-payload.md) | Webhook contract Clay must POST. |
| [`docs/gemini-prompt.md`](docs/gemini-prompt.md) | Versioned prompt design notes. |
| [`docs/gong-api-notes.md`](docs/gong-api-notes.md) | Gong Engage endpoints + curl test plan. |
| [`render.yaml`](render.yaml) | Render web service + Postgres deployment config. |

## Quickstart (local dev)

```bash
# 1. Create venv (Python 3.11+; this repo was developed on 3.13)
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# 2. Configure secrets
cp .env.example .env
# Edit .env: paste DATABASE_URL (Render external), GEMINI_API_KEY, etc.

# 3. Run tests (hermetic — no real services hit)
pytest

# 4. Run the service
uvicorn app.main:app --reload

# 5. In another shell, fire a sample payload
curl -X POST http://localhost:8000/clay-signal \
  -H 'Content-Type: application/json' \
  -d @sample.json
```

Expect a JSON response with `draft_id` and the full generated outreach. A row lands in your Postgres `drafts` table.

## Where things live

**Want to change how prompts get built?** → [`app/gemini.py`](app/gemini.py) (prompt assembly + Gemini call).

**Want to change per-signal guidance?** → Edit [`docs/signals/<type>.md`](docs/signals/) — the "Outreach guidance for Gemini" section is auto-loaded at startup. Restart the service (or call `signals.reload_contexts()` in dev) to pick up changes.

**Want to add a new signal type?** → Create `docs/signals/<new_type>.md` following the structure in [`docs/signals/hiring_intelligence.md`](docs/signals/hiring_intelligence.md). No code changes needed if the guidance section is filled in.

**Want to change validation?** → [`app/schemas.py`](app/schemas.py) (Pydantic models for Clay payload).

**Want to change the Postgres schema?** → [`docs/postgres-setup.md`](docs/postgres-setup.md) (run new migrations there).

## What's built vs deferred

**Built and tested:**
- `POST /clay-signal` end-to-end (validate → Gemini → Postgres insert)
- Signal context loading from MD files (only non-stub signals load)
- `POST /admin/drafts/{id}/approve`, `/edit` and `/ignore`

**Pending:**
- Slack `chat.postMessage` after draft insert
- `POST /slack-events` for reply handling
- Gong Engage integration on approve (client and approve endpoint are written and tested against mocks, not yet against a live Gong account)
- Render deployment (works locally; deploy when ready)

## Deploy to Render

When ready:

1. Initialize git: `git init && git add . && git commit -m "initial"`. Push to a GitHub repo.
2. In Render dashboard → **New + → Blueprint** → connect the repo → it reads [`render.yaml`](render.yaml) and provisions the service + (optionally) a fresh Postgres.
3. In the service's **Environment** tab, paste the secret env vars (`GEMINI_API_KEY`, `SLACK_*`, `GONG_*`). `DATABASE_URL` auto-wires if you let Render create the Postgres.
4. Point Clay's webhook at `https://<your-service>/clay-signal`.

To use a Postgres database you already have, edit `render.yaml` to remove the `databases:` block and set `DATABASE_URL` manually in the service's Environment.

## Risks to watch

- **Set `SERVICE_TOKEN` on anything public.** Without it, anyone who finds the address can approve outreach. Clay sends it in the `X-Service-Token` header. Render generates one for you.
- **Gong content-override is gated.** Run the curl test plan in [docs/gong-api-notes.md](docs/gong-api-notes.md) *before* wiring the approve flow.
- **Render free Postgres expires in 90 days.** If you stay on Free, set a calendar reminder to migrate.
- **Gemini structured output drift.** Pinned to `gemini-2.5-flash`. Swapping models = retest.
