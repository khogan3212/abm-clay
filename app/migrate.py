"""Create or update the tables from schema.sql. Safe to run again: python -m app.migrate"""

from pathlib import Path

from app.db import get_conn

SCHEMA = Path(__file__).resolve().parent.parent / "schema.sql"


def main() -> None:
    with get_conn() as conn, conn.transaction():
        conn.execute(SCHEMA.read_text(encoding="utf-8"))
    print("schema is up to date")


if __name__ == "__main__":
    main()
