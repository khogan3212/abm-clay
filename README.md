# ABM Clay

A FastAPI service that turns a Clay intent signal into a drafted outreach sequence, holds it for a person to review, and enrolls the prospect in a Gong Engage flow with the approved copy.

Northwind, the people and the sample payloads are invented.

**Where it stands**

| | |
|---|---|
| Built and tested | Signal intake, Gemini drafting, Postgres storage, and review over HTTP: read, edit, approve, ignore, resolve |
| Never run live | The Gong client. It follows Gong's public API reference and is tested against a fake. The Render config has not been deployed either. |
| Not built | Slack. Review happens through the `/admin` endpoints. |
| Mostly empty | Signal guidance. `hiring_intelligence` is written; the other 12 types are stubs, and their drafts use the general prompt only. |

```
Clay ──▶ POST /clay-signal ──▶ validate ──▶ Gemini ──▶ Postgres (draft waits)
                                                             │
                             a person: read, edit, ignore or approve
                                                             ▼
                                            Gong Engage  +  Postgres (feedback)
```

## Repo layout

| Path | What |
|---|---|
| [`app/`](app/) | FastAPI service code (config, schemas, db, gemini, signals, routes). |
| [`app/main.py`](app/main.py) | App entrypoint — wires routes, health check, lifespan. |
| [`app/routes/clay.py`](app/routes/clay.py) | `POST /clay-signal` — the main intake endpoint. |
| [`app/routes/admin.py`](app/routes/admin.py) | The review endpoints. |
| [`app/gemini.py`](app/gemini.py) | Gemini API client + prompt builder. |
| [`app/gong.py`](app/gong.py) | Gong Engage client. |
| [`schema.sql`](schema.sql) | Tables. `python -m app.migrate` applies it. |
| [`app/signals.py`](app/signals.py) | Loads per-signal guidance from [docs/signals/*.md](docs/signals/). |
| [`tests/`](tests/) | pytest suite. Fake Gemini and Gong, real Postgres when you give it one. |
| [`docs/signals/`](docs/signals/) | Per-signal outreach guidance — source of truth, loaded by `app/signals.py`. |
| [`docs/postgres-setup.md`](docs/postgres-setup.md) | Render Postgres signup and useful queries. |
| [`docs/clay-payload.md`](docs/clay-payload.md) | Webhook contract Clay must POST. |
| [`docs/gemini-prompt.md`](docs/gemini-prompt.md) | Prompt design notes. |
| [`docs/gong-api-notes.md`](docs/gong-api-notes.md) | Gong Engage calls, their limits and a curl test plan. |
| [`render.yaml`](render.yaml) | Render web service + Postgres deployment config. |

## Quickstart (local dev)

You need Python 3.11+, a local Postgres and a Gemini API key.

```bash
# 1. Install
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# 2. Configure
cp .env.example .env
# Edit .env: set DATABASE_URL and GEMINI_API_KEY. Set SERVICE_TOKEN if others can reach the service.

# 3. Create the database and its tables
createdb abm_clay        # skip if DATABASE_URL points at a database you already have
python -m app.migrate

# 4. Run the service
uvicorn app.main:app --reload

# 5. In another shell, send the sample signal
curl -X POST http://localhost:8000/clay-signal \
  -H 'Content-Type: application/json' \
  -H "X-Service-Token: $SERVICE_TOKEN" \
  -d @sample.json
```

The token header is only needed when `SERVICE_TOKEN` is set in `.env`; export the same value in this shell first. The response has a `draft_id` and the generated outreach. Send the same signal again and you get the same draft back. `http://localhost:8000/docs` lists every endpoint; once `SERVICE_TOKEN` is set it needs the header too, so use `curl`.

### Tests

```bash
pytest                                                             # no database: the review tests skip
TEST_DATABASE_URL=postgresql://localhost:5432/abm_clay pytest       # everything
```

The tests never call Gemini or Gong, and they ignore your `.env`. The database tests use a temporary schema and drop it at the end. CI runs them all against Postgres 18.

## Reviewing a draft

All under `/admin/drafts/{id}`, with the token header if you set one.

| Call | What it does |
|---|---|
| `GET` | Shows the draft, its state and its `version`. |
| `POST /edit` | Changes any of the copy, or adds `crm_id`: `{"version": 1, "call_hook": "..."}`. The draft keeps waiting, one version higher. |
| `POST /approve` | Enrolls the prospect in Gong with the draft's emails: `{"version": 2}`. |
| `POST /ignore` | Closes the draft, with an optional `reason`. |
| `POST /resolve` | Finishes a draft whose Gong result is unknown: `{"enrolled": true}` or `false`. |

How approval stays safe:

- **You approve what you read.** `/edit` and `/approve` need the `version` you read. If someone changed the draft since, you get 409 and nothing is saved or sent.
- **One approval wins.** The draft is claimed in a single database update before Gong is called. Other requests get 409.
- **The copy travels with the enrollment.** Both go to Gong in one request. The service first reads the flow, and refuses it unless it has exactly 4 email steps, so no email step is left with template text.
- **Unknown is not failure.** If Gong times out, the prospect may be enrolled. The draft moves to `check_gong` and cannot be approved again until a person has looked in Gong and called `/resolve`. A crash mid-approval can be resolved the same way after 10 minutes.

Only the emails go to Gong. The call hook and LinkedIn copy stay in the draft for the SDR to use. `send_after_days` is only a suggestion: Gong's API has no field for it, so the delays set in the flow decide when each email goes out. See [docs/gong-api-notes.md](docs/gong-api-notes.md) for the limits of what Gong confirms.

## Where things live

**Want to change how prompts get built?** → [`app/gemini.py`](app/gemini.py) (prompt assembly + Gemini call).

**Want to change per-signal guidance?** → Edit [`docs/signals/<type>.md`](docs/signals/) — the "Outreach guidance for Gemini" section is auto-loaded at startup. Restart the service (or call `signals.reload_contexts()` in dev) to pick up changes.

**Want to add a new signal type?** → Create `docs/signals/<new_type>.md` following the structure in [`docs/signals/hiring_intelligence.md`](docs/signals/hiring_intelligence.md). No code changes needed. `*(TODO ...)*` notes are left out of the prompt.

**Want to change validation?** → [`app/schemas.py`](app/schemas.py) (Pydantic models for Clay payload).

**Want to change the Postgres schema?** → [`schema.sql`](schema.sql), written so it can run again on an existing database.

## Deploy to Render

This config has not been deployed yet.

1. Push the repo to your own GitHub account.
2. In Render dashboard → **New + → Blueprint** → connect the repo → it reads [`render.yaml`](render.yaml) and provisions the service + (optionally) a fresh Postgres.
3. In the service's **Environment** tab, paste the secret env vars (`GEMINI_API_KEY`, `GONG_*`). The `SLACK_*` ones are unused, so leave them blank. `DATABASE_URL` auto-wires if you let Render create the Postgres.
4. The tables are created before each deploy by `python -m app.migrate`. That step needs a paid web service, which `render.yaml` asks for.
5. Point Clay's webhook at `https://<your-service>/clay-signal`, with the generated `SERVICE_TOKEN` in the `X-Service-Token` header.

To use a Postgres database you already have, edit `render.yaml` to remove the `databases:` block and set `DATABASE_URL` manually in the service's Environment.

## Risks to watch

- **Set `SERVICE_TOKEN` on anything public.** Without it, anyone who finds the address can approve outreach. Clay sends it in the `X-Service-Token` header. Render generates one for you.
- **Gong is untested live.** Run the curl test plan in [docs/gong-api-notes.md](docs/gong-api-notes.md) with a test contact before approving a real one.
- **`/health` only says the process is up.** It does not check the database.
- **Free Render Postgres [expires after 30 days](https://render.com/docs/free).** Upgrade it before you rely on it.
- **Gemini structured output drift.** Pinned to `gemini-2.5-flash`. Swapping models = retest.
