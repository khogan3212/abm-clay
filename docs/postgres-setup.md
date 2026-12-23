# Postgres Setup (Render)

The Python service stores drafts and feedback in Postgres via `psycopg` (see [`app/db.py`](../app/db.py)).

**Host:** [Render](https://render.com) — managed Postgres alongside the Python web service.

---

## 1. Create a Render Postgres database

In the Render dashboard → **New +** → **PostgreSQL**.

Fill in:

| Field | Value |
|---|---|
| Name | `abm-clay` |
| Project | *leave blank* (optional) |
| Database | `abm_clay` |
| User | *leave blank* (auto-generated) |
| Region | `Oregon (US West)` (or whatever matches your existing services) |
| PostgreSQL Version | `18` (latest stable) |
| Datadog API Key / Region | skip |
| Plan → Instance Type | **Free** (256 MB / 1 GB storage / $0) — or a paid type if you want to keep the data |
| Storage Autoscaling / High Availability | leave disabled |

**Heads up: a free Render Postgres database [expires 30 days after creation](https://render.com/docs/free).** Render deletes it 14 days later unless you upgrade.

Click **Create Database**. It takes ~1 minute to provision.

---

## 2. Grab the connection info

On the database's page in Render → scroll to **Connections**. Render gives you several values:

- **Hostname** — e.g. `dpg-xxx-a.oregon-postgres.render.com`
- **Port** — `5432`
- **Database** — `abm_clay`
- **Username** — the auto-generated user (e.g. `abm_clay_user`)
- **Password** — click the eye icon to reveal
- **Internal Database URL** — only works from Render services. Use it when the service also runs on Render.
- **External Database URL** — full `postgres://...` URL. Use it from your own machine.

Copy the **External Database URL** somewhere safe.

---

## 3. Create the schema

Set `DATABASE_URL` in `.env` (step 4), then run [`schema.sql`](../schema.sql) from the repo root:

```bash
python -m app.migrate
```

It is safe to run again, and it updates a database made by an earlier version. On Render, `render.yaml` runs it before each deploy.

To confirm, open psql:

```sql
\dt
```

You should see two rows: `drafts` and `feedback`.

---

## 4. Wire the connection into the Python service

Copy the **External Database URL** from Render's Connections panel and paste it as `DATABASE_URL` in your local `.env` (and later as the same env var on the Render web service). The format Render gives you (`postgresql://user:password@host:5432/db`) is exactly what `psycopg` expects — no parsing needed.

If `?sslmode=require` isn't already appended, add it: Render requires SSL, and `psycopg` honors that query parameter.

Verify the connection (the test suite does not use this database):

```bash
.venv/bin/python - <<'PY'
from app.db import get_conn
with get_conn() as conn, conn.cursor() as cur:
    cur.execute("select count(*) as n from drafts")
    print(cur.fetchone())
PY
```

Expected output: `{'n': 0}` (or whatever count if you've inserted rows).

---

## 5. Useful one-off queries

Run these in Render's PSQL shell (or any Postgres client) for spot-checks:

```sql
-- Most recent drafts
SELECT id, signal->>'type' AS signal_type,
       prospect->>'email' AS email,
       outcome, created_at
FROM drafts ORDER BY created_at DESC LIMIT 20;

-- Outcomes breakdown by signal type
SELECT signal_type, outcome, count(*)
FROM feedback GROUP BY 1, 2 ORDER BY 1, 2;

-- Drafts to check in Gong, then finish with POST /admin/drafts/{id}/resolve
SELECT id, outcome, last_error, claimed_at
FROM drafts
WHERE outcome = 'check_gong'
   OR (outcome = 'approving' AND claimed_at < now() - interval '10 minutes');

-- Drafts still waiting for review
SELECT id, prospect->>'email' AS email,
       extract(epoch from (now() - created_at))/3600 AS hours_pending
FROM drafts WHERE outcome IS NULL ORDER BY created_at;
```

A later version could use the last query to chase drafts older than a day.
