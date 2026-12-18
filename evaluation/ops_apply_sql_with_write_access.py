"""Allowlisted production SQL runner for Tier 3-4 migration, rollback test, and cleanup.

Requires --i-confirm-production and reads DB URL strictly via db_readonly_connection._db_url()
without ever printing or logging credentials.
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg2

from db_readonly_connection import _db_url

EVAL_DIR = Path(__file__).resolve().parent
APPLY_LOG_PATH = EVAL_DIR / "data" / "ops" / "apply_log.jsonl"
VN_TZ = timezone(timedelta(hours=7))

ALLOWLIST = {
    Path("E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/supabase/migrations/20261219120000_recommendation_evaluation_tracking.sql").resolve(),
    Path("E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/supabase/migrations/20261219150000_attempt_rec_attributed_at.sql").resolve(),
    Path("E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/supabase/tests/recommendation_evaluation_tracking.sql").resolve(),
    Path("E:/Thuc tap tot nghiep/ielts-grader-project/evaluation/ops_sql/cleanup_tracking_trial_data.sql").resolve(),
    Path("E:/Thuc tap tot nghiep/ielts-grader-project/evaluation/ops_sql/disable_tracking_flags.sql").resolve(),
    Path("E:/Thuc tap tot nghiep/ielts-grader-project/evaluation/ops_sql/enable_tracking_trial_flags.sql").resolve(),
    Path("E:/Thuc tap tot nghiep/ielts-grader-project/evaluation/ops_sql/rollback_tracking_migration.sql").resolve(),
}


def _append_log(entry: dict) -> None:
    APPLY_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with APPLY_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Apply an allowlisted SQL file to production DB")
    ap.add_argument("--i-confirm-production", action="store_true", help="Required explicit guard")
    ap.add_argument("sql_file", type=Path)
    args = ap.parse_args()

    if not args.i_confirm_production:
        print("ABORT: thiếu cờ --i-confirm-production", file=sys.stderr)
        return 2

    target = args.sql_file.resolve()
    if target not in ALLOWLIST:
        print(f"ABORT: file không nằm trong ALLOWLIST: {target}", file=sys.stderr)
        return 2
    if not target.is_file():
        print(f"ABORT: không tìm thấy file: {target}", file=sys.stderr)
        return 2

    sql_text = target.read_text(encoding="utf-8")
    file_sha = hashlib.sha256(target.read_bytes()).hexdigest()
    notices: list[str] = []
    status = "OK"
    err_detail = ""
    conn = None
    try:
        conn = psycopg2.connect(_db_url(), connect_timeout=20)
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SET lock_timeout = '5s'; SET statement_timeout = '60s';")
            cur.execute(sql_text)
        notices = [n.strip() for n in conn.notices if n and n.strip()]
    except Exception as exc:
        if conn is not None:
            notices = [n.strip() for n in conn.notices if n and n.strip()]
        status = f"{type(exc).__name__}: {exc}"
        err_detail = status
    finally:
        if conn is not None:
            conn.close()

    for n in notices:
        print(n)
    print(f"RESULT: {status}")

    _append_log({
        "ts_vn": datetime.now(VN_TZ).isoformat(),
        "file": str(target),
        "sha256": file_sha,
        "status": status,
        "notices_count": len(notices),
    })
    return 0 if not err_detail else 1


if __name__ == "__main__":
    raise SystemExit(main())
