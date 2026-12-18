"""Read-only Postgres connection for offline evaluation.

Reads SUPABASE_DB_URL from backend/.env without printing it. Every session is forced READ ONLY so the
evaluation pipeline can never write to the production database.
"""
from pathlib import Path

import psycopg2
import psycopg2.extras

ENV_FILE = Path(__file__).resolve().parent.parent / "backend" / ".env"


def _db_url() -> str:
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if line.startswith("SUPABASE_DB_URL="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("SUPABASE_DB_URL missing in backend/.env")


def connect():
    conn = psycopg2.connect(_db_url(), connect_timeout=20)
    conn.set_session(readonly=True, autocommit=False)
    return conn


def query(sql: str, params=None) -> list[dict]:
    with connect() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params)
        return [dict(r) for r in cur.fetchall()]
