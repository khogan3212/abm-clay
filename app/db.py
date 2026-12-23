from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.config import settings

# An approve request cannot still be running after this long, so its claim was left by a crash.
STALE_CLAIM_MINUTES = 10

DRAFT_COLUMNS = (
    "id::text, version, created_at, prospect, signal, company, generated, assigned_sdr, outcome, "
    "ignore_reason, claimed_at, last_error, gong_flow_instance_id"
)


@contextmanager
def get_conn() -> Iterator[psycopg.Connection]:
    """Yield a Postgres connection that auto-commits and closes on exit."""
    with psycopg.connect(settings.database_url, row_factory=dict_row, autocommit=True) as conn:
        yield conn


def _one(sql: str, params: tuple) -> dict | None:
    with get_conn() as conn:
        return conn.execute(sql, params).fetchone()


def insert_draft(
    *,
    idempotency_key: str,
    prospect: dict,
    signal: dict,
    company: dict,
    generated: dict,
    assigned_sdr: str | None,
) -> str | None:
    """Insert a draft and return its UUID, or None when this signal already has one."""
    row = _one(
        """
        INSERT INTO drafts (idempotency_key, prospect, signal, company, generated, assigned_sdr)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (idempotency_key) DO NOTHING
        RETURNING id::text
        """,
        (
            idempotency_key,
            Jsonb(prospect),
            Jsonb(signal),
            Jsonb(company),
            Jsonb(generated),
            assigned_sdr,
        ),
    )
    return row["id"] if row else None


def get_draft(draft_id: str) -> dict | None:
    return _one(f"SELECT {DRAFT_COLUMNS} FROM drafts WHERE id = %s::uuid", (draft_id,))


def get_draft_by_key(key: str) -> dict | None:
    return _one(f"SELECT {DRAFT_COLUMNS} FROM drafts WHERE idempotency_key = %s", (key,))


def claim_draft(draft_id: str, version: int) -> dict | None:
    """Take a waiting draft for approval, if it is still this version. Only one caller can
    win; the others get None."""
    return _one(
        f"""
        UPDATE drafts SET outcome = 'approving', claimed_at = now(), last_error = NULL
        WHERE id = %s::uuid AND outcome IS NULL AND version = %s
        RETURNING {DRAFT_COLUMNS}
        """,
        (draft_id, version),
    )


def release_draft(draft_id: str, error: str) -> None:
    """Gong did not enroll the prospect, so the draft goes back to waiting."""
    _one(
        """
        UPDATE drafts SET outcome = NULL, claimed_at = NULL, last_error = %s
        WHERE id = %s::uuid AND outcome = 'approving' RETURNING id
        """,
        (error, draft_id),
    )


def flag_draft(draft_id: str, error: str) -> None:
    """Nobody knows whether Gong enrolled the prospect, so block the draft until a person looks."""
    _one(
        """
        UPDATE drafts SET outcome = 'check_gong', last_error = %s
        WHERE id = %s::uuid AND outcome = 'approving' RETURNING id
        """,
        (error, draft_id),
    )


def update_waiting_draft(
    draft_id: str, version: int, *, prospect: dict, generated: dict, feedback: dict
) -> bool:
    """Save a person's edits. False when the draft has changed or is no longer waiting."""
    return _close(
        "UPDATE drafts SET prospect = %s, generated = %s, version = version + 1 "
        "WHERE id = %s::uuid AND outcome IS NULL AND version = %s",
        (Jsonb(prospect), Jsonb(generated), draft_id, version),
        draft_id,
        feedback,
    )


def finish_approval(draft_id: str, *, flow_instance_id: str | None, feedback: dict) -> bool:
    return _close(
        "UPDATE drafts SET outcome = 'approved', gong_flow_instance_id = %s, last_error = NULL "
        "WHERE id = %s::uuid AND outcome = 'approving'",
        (flow_instance_id, draft_id),
        draft_id,
        feedback,
    )


def ignore_draft(draft_id: str, *, reason: str, feedback: dict) -> bool:
    return _close(
        "UPDATE drafts SET outcome = 'ignored', ignore_reason = %s "
        "WHERE id = %s::uuid AND outcome IS NULL",
        (reason, draft_id),
        draft_id,
        feedback,
    )


def resolve_draft(draft_id: str, *, enrolled: bool, feedback: dict) -> bool:
    """Record what a person found in Gong. False when the draft does not need it."""
    return _close(
        "UPDATE drafts SET outcome = %s, claimed_at = NULL "
        "WHERE id = %s::uuid AND (outcome = 'check_gong' OR (outcome = 'approving' "
        "AND claimed_at < now() - make_interval(mins => %s)))",
        ("approved" if enrolled else None, draft_id, STALE_CLAIM_MINUTES),
        draft_id,
        feedback,
    )


def _close(update: str, params: tuple, draft_id: str, feedback: dict) -> bool:
    """Run a guarded update and log its feedback row together, or neither."""
    with get_conn() as conn, conn.transaction():
        if conn.execute(update, params).rowcount == 0:
            return False
        conn.execute(
            """
            INSERT INTO feedback (draft_id, signal_type, outcome, ignore_reason,
                                  original_text, final_sent_text, notes)
            VALUES (%s::uuid, %s, %s, %s, %s, %s, %s)
            """,
            (
                draft_id,
                feedback["signal_type"],
                feedback["outcome"],
                feedback.get("ignore_reason"),
                feedback.get("original_text"),
                feedback.get("final_sent_text"),
                feedback.get("notes"),
            ),
        )
        return True
