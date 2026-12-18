"""Unit tests for rec_attributed_at ops checks, allowlist, and DB reader fallback (no DB calls)."""
import json
import sys
from pathlib import Path

import pandas as pd

EVAL_DIR = Path(__file__).resolve().parent.parent
if str(EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(EVAL_DIR))

import ops_apply_sql_with_write_access as ops_apply  # noqa: E402
import ops_tracking_migration_checks as ops_checks  # noqa: E402
import tier34_data_readers as readers  # noqa: E402


def test_allowlist_contains_rec_attributed_at_migration():
    expected = Path(
        "E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/supabase/migrations/20261219150000_attempt_rec_attributed_at.sql"
    ).resolve()
    assert expected in ops_apply.ALLOWLIST


def test_post_attributed_at_checks_pass_and_fail(monkeypatch, tmp_path):
    pre_file = tmp_path / "pre_counts.json"
    pre_file.write_text(json.dumps({"attempts": 42, "learner_profiles": 5}), encoding="utf-8")
    monkeypatch.setattr(ops_checks, "PRE_COUNTS_PATH", pre_file)
    monkeypatch.setattr(ops_checks, "_row_counts", lambda: {"attempts": 42, "learner_profiles": 5})

    monkeypatch.setattr(ops_checks, "query", lambda _sql: [{"data_type": "timestamp with time zone", "is_nullable": "YES"}])
    res_ok = ops_checks._run_post_attributed_at()
    assert all(ok for _, ok, _ in res_ok)

    monkeypatch.setattr(ops_checks, "query", lambda _sql: [])
    res_missing = ops_checks._run_post_attributed_at(expected_attempts=99)
    assert [ok for _, ok, _ in res_missing] == [False, False]


def test_load_rec_attempts_handles_present_and_missing_rec_attributed_at(monkeypatch):
    class _FakeCur:
        def __init__(self, col_exists: bool):
            self.col_exists = col_exists
            self.step = 0
            self.description = []

        def __enter__(self):
            return self

        def __exit__(self, *_a):
            return False

        def execute(self, sql, params=None):
            self._sql = sql
            self._params = params
            if params is None:
                base = ["id", "learner_id", "test_id", "skill", "mode", "status",
                        "started_at", "submitted_at", "band", "rec_impression_id", "rec_rank"]
                cols = base + (["rec_attributed_at"] if self.col_exists else []) + ["non_empty"]
                self.description = [(c,) for c in cols]

        def fetchone(self):
            col = self._params[1]
            return (True if col in ("rec_impression_id", "rec_rank") else self.col_exists,)

        def fetchall(self):
            row = ["a1", "u1", "t1", "reading", "practice", "scored",
                   "2026-12-18T10:00:00Z", "2026-12-18T11:00:00Z", 6.5, "imp1", 1]
            if self.col_exists:
                row.append("2026-12-19T01:00:00Z")
            row.append(10)
            return [tuple(row)]

    class _FakeConn:
        def __init__(self, col_exists: bool):
            self.col_exists = col_exists

        def cursor(self):
            return _FakeCur(self.col_exists)

    monkeypatch.setattr(readers, "_salt", lambda: b"test-salt")
    df_with = readers.load_rec_attempts(_FakeConn(True), excluded=set())
    assert "rec_attributed_at" in df_with.columns and pd.notna(df_with["rec_attributed_at"].iloc[0])

    df_without = readers.load_rec_attempts(_FakeConn(False), excluded=set())
    assert "rec_attributed_at" in df_without.columns and pd.isna(df_without["rec_attributed_at"].iloc[0])
