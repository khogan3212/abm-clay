from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

from app.config import settings


@contextmanager
def get_conn() -> Iterator[psycopg.Connection]:
    """Yield a Postgres connection that auto-commits and closes on exit."""
    with psycopg.connect(settings.database_url, row_factory=dict_row, autocommit=True) as conn:
        yield conn


def insert_draft(
    *,
    prospect: dict,
    signal: dict,
    company: dict,
    generated: dict,
    assigned_sdr: str | None,
) -> str:
    """Insert a draft row and return its UUID as a string."""
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO drafts (prospect, signal, company, generated, assigned_sdr)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id::text
            """,
            (
                psycopg.types.json.Jsonb(prospect),
                psycopg.types.json.Jsonb(signal),
                psycopg.types.json.Jsonb(company),
                psycopg.types.json.Jsonb(generated),
                assigned_sdr,
            ),
        )
        row = cur.fetchone()
        assert row is not None
        return row["id"]


def update_draft(draft_id: str, **fields) -> None:
    if not fields:
        return
    set_clause = ", ".join(f"{k} = %s" for k in fields)
    params = list(fields.values()) + [draft_id]
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE drafts SET {set_clause} WHERE id = %s::uuid", params)


def get_draft_by_slack_ts(slack_ts: str) -> dict | None:
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM drafts WHERE slack_ts = %s LIMIT 1", (slack_ts,))
        return cur.fetchone()


def insert_feedback(
    *,
    draft_id: str,
    signal_type: str,
    outcome: str,
    ignore_reason: str | None = None,
    original_text: str | None = None,
    final_sent_text: str | None = None,
    notes: str | None = None,
) -> None:
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO feedback (draft_id, signal_type, outcome, ignore_reason,
                                  original_text, final_sent_text, notes)
            VALUES (%s::uuid, %s, %s, %s, %s, %s, %s)
            """,
            (draft_id, signal_type, outcome, ignore_reason, original_text, final_sent_text, notes),
        )
