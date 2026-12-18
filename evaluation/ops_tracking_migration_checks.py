"""Read-only pre/post checks for the Tier 3-4 evaluation tracking migration."""
import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from db_readonly_connection import query

EVAL_DIR = Path(__file__).resolve().parent
OPS_DIR = EVAL_DIR / "data" / "ops"
PRE_COUNTS_PATH = OPS_DIR / "pre_counts.json"
PRE_SNAPSHOT_PATH = OPS_DIR / "pre_snapshot.json"
VN_TZ = timezone(timedelta(hours=7))

NEW_TABLES = ("recommendation_impressions", "learner_goal_history", "research_consents", "experiment_assignments")
SENSITIVE_WORDS = ("key", "secret", "token", "password")


def _has_long_str(val: Any, limit: int = 40) -> bool:
    if isinstance(val, str):
        return len(val) > limit
    if isinstance(val, dict):
        return any(_has_long_str(v, limit) for v in val.values())
    return isinstance(val, list) and any(_has_long_str(v, limit) for v in val)


def _sanitize_setting_row(row: dict[str, Any]) -> dict[str, Any]:
    k, v = str(row.get("key") or ""), row.get("value")
    if any(w in k.lower() for w in SENSITIVE_WORDS) or _has_long_str(v, 40):
        return {"key": k, "redacted": True}
    return {"key": k, "value": v, "updated_at": str(row.get("updated_at") or "")}


def _row_counts() -> dict[str, int]:
    r = query("SELECT (SELECT count(*)::int FROM public.attempts) AS a, (SELECT count(*)::int FROM public.learner_profiles) AS lp")[0]
    return {"attempts": int(r["a"]), "learner_profiles": int(r["lp"])}


def _save_pre_artifacts() -> dict[str, int]:
    OPS_DIR.mkdir(parents=True, exist_ok=True)
    counts = _row_counts()
    now_vn = datetime.now(VN_TZ).isoformat()
    PRE_COUNTS_PATH.write_text(json.dumps({**counts, "captured_at_vn": now_vn}, indent=2), encoding="utf-8")

    cols = query(
        "SELECT table_name, column_name, data_type, udt_name, is_nullable "
        "FROM information_schema.columns "
        "WHERE table_schema = 'public' AND table_name IN ('attempts', 'learner_profiles') "
        "ORDER BY table_name, ordinal_position"
    )
    trigs = query(
        "SELECT c.relname AS table_name, t.tgname AS trigger_name "
        "FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid "
        "WHERE c.relnamespace = 'public'::regnamespace AND NOT t.tgisinternal "
        "AND c.relname IN ('attempts', 'learner_profiles') ORDER BY 1, 2"
    )
    settings_rows = query("SELECT key, value, updated_at FROM public.system_settings ORDER BY key")
    snap = {
        "captured_at_vn": now_vn,
        "counts": counts,
        "columns": cols,
        "triggers": trigs,
        "system_settings": [_sanitize_setting_row(r) for r in settings_rows],
    }
    PRE_SNAPSHOT_PATH.write_text(json.dumps(snap, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return counts


def _run_pre() -> list[tuple[str, bool, str]]:
    existing_tbls = {r["table_name"] for r in query("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND table_name = ANY(%s)", (list(NEW_TABLES),))}
    att_cols = {r["column_name"] for r in query("SELECT column_name FROM information_schema.columns WHERE table_schema = 'public' AND table_name = 'attempts' AND column_name IN ('rec_impression_id', 'rec_rank')")}
    band_ok = bool(query("SELECT 1 FROM pg_type WHERE typnamespace = 'public'::regnamespace AND typname = 'band' AND typtype = 'd'"))
    fn_rows = query("SELECT 1 FROM pg_proc WHERE pronamespace = 'public'::regnamespace AND proname = 'log_learner_goal_history'")
    lp_trigs = query("SELECT t.tgname FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid WHERE c.relnamespace = 'public'::regnamespace AND c.relname = 'learner_profiles' AND NOT t.tgisinternal")
    set_keys = {r["key"] for r in query("SELECT key FROM public.system_settings WHERE key IN ('recommendation_tracking', 'experiment_config')")}
    long_tx = query("SELECT pid, state, age(now(), xact_start)::text AS age FROM pg_stat_activity WHERE datname = current_database() AND pid <> pg_backend_pid() AND xact_start IS NOT NULL AND xact_start < now() - interval '30 seconds'")
    counts = _save_pre_artifacts()
    return [
        ("4 bảng mới chưa tồn tại", not existing_tbls, f"found={sorted(existing_tbls)}"),
        ("attempts chưa có 2 cột mới", not att_cols, f"found={sorted(att_cols)}"),
        ("domain public.band tồn tại", band_ok, f"exists={band_ok}"),
        ("chưa có hàm log_learner_goal_history", not fn_rows, f"count={len(fn_rows)}"),
        ("learner_profiles chưa có trigger", not lp_trigs, f"found={[r['tgname'] for r in lp_trigs]}"),
        ("system_settings chưa có 2 khoá mới", not set_keys, f"found={sorted(set_keys)}"),
        ("không có transaction treo > 30s", not long_tx, f"count={len(long_tx)}"),
        ("lưu pre_counts & pre_snapshot", PRE_COUNTS_PATH.exists() and PRE_SNAPSHOT_PATH.exists(), str(counts)),
    ]


def _schema_and_flag_checks() -> list[tuple[str, bool, str]]:
    rls_rows = query("SELECT relname, relrowsecurity FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relname = ANY(%s)", (list(NEW_TABLES),))
    rls_map = {r["relname"]: bool(r["relrowsecurity"]) for r in rls_rows}
    cols = query("SELECT column_name, is_nullable FROM information_schema.columns WHERE table_schema = 'public' AND table_name = 'attempts' AND column_name IN ('rec_impression_id', 'rec_rank')")
    col_map = {r["column_name"]: r["is_nullable"] == "YES" for r in cols}
    trig_ok = bool(query("SELECT 1 FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid WHERE c.relnamespace = 'public'::regnamespace AND c.relname = 'learner_profiles' AND t.tgname = 'trg_learner_goal_history' AND NOT t.tgisinternal"))
    fn_rows = query("SELECT prosecdef FROM pg_proc WHERE pronamespace = 'public'::regnamespace AND proname = 'log_learner_goal_history'")
    fn_secdef = bool(fn_rows and fn_rows[0]["prosecdef"])
    priv_rows = query("SELECT t, has_table_privilege('authenticated', 'public.' || t, 'SELECT') AS can_sel FROM unnest(%s::text[]) AS t", (list(NEW_TABLES),))
    priv_ok = len(priv_rows) == 4 and all(not r["can_sel"] for r in priv_rows)
    set_rows = {r["key"]: r["value"] for r in query("SELECT key, value FROM public.system_settings WHERE key IN ('recommendation_tracking', 'experiment_config')")}
    rt, ec = set_rows.get("recommendation_tracking"), set_rows.get("experiment_config")
    flags_ok = isinstance(rt, dict) and rt.get("logging_enabled") is False and isinstance(ec, dict) and ec.get("active") == "none" and ec.get("starts_at") is None and ec.get("ends_at") is None
    return [
        ("4 bảng mới tồn tại & bật RLS", set(rls_map) == set(NEW_TABLES) and all(rls_map.values()), str(rls_map)),
        ("attempts có 2 cột mới nullable", col_map == {"rec_impression_id": True, "rec_rank": True}, str(col_map)),
        ("trigger trg_learner_goal_history tồn tại", trig_ok, str(trig_ok)),
        ("hàm log_learner_goal_history SECURITY DEFINER", fn_secdef, str(fn_secdef)),
        ("authenticated bị chặn SELECT cả 4 bảng mới", priv_ok, str(priv_rows)),
        ("2 khoá system_settings đã tắt", flags_ok, str(set_rows)),
    ]


def _run_post() -> list[tuple[str, bool, str]]:
    pre = json.loads(PRE_COUNTS_PATH.read_text(encoding="utf-8"))
    cur = _row_counts()
    counts_ok = cur["attempts"] == pre["attempts"] and cur["learner_profiles"] == pre["learner_profiles"]
    return _schema_and_flag_checks() + [
        ("số dòng attempts & learner_profiles không đổi", counts_ok, f"pre={pre['attempts']}/{pre['learner_profiles']} cur={cur['attempts']}/{cur['learner_profiles']}"),
    ]


def _run_cleaned() -> list[tuple[str, bool, str]]:
    r = query(
        "SELECT (SELECT count(*)::int FROM public.recommendation_impressions) AS ri, "
        "(SELECT count(*)::int FROM public.research_consents) AS rc, "
        "(SELECT count(*)::int FROM public.experiment_assignments) AS ea, "
        "(SELECT count(*)::int FROM public.attempts WHERE rec_impression_id IS NOT NULL) AS att_rec, "
        "(SELECT count(*)::int FROM public.attempts WHERE rec_rank IS NOT NULL) AS att_rank"
    )[0]
    empty_ok = r["ri"] == 0 and r["rc"] == 0 and r["ea"] == 0
    att_ok = r["att_rec"] == 0 and r["att_rank"] == 0
    return _schema_and_flag_checks() + [
        ("3 bảng thử nghiệm trống (0 dòng)", empty_ok, f"ri={r['ri']} rc={r['rc']} ea={r['ea']}"),
        ("attempts không còn rec_impression_id/rec_rank", att_ok, f"att_rec={r['att_rec']} att_rank={r['att_rank']}"),
    ]


def _run_post_attributed_at(expected_attempts: int | None = None) -> list[tuple[str, bool, str]]:
    cols = query(
        "SELECT data_type, is_nullable FROM information_schema.columns "
        "WHERE table_schema = 'public' AND table_name = 'attempts' AND column_name = 'rec_attributed_at'"
    )
    col_ok = len(cols) == 1 and cols[0]["is_nullable"] == "YES"
    exp = expected_attempts
    if exp is None:
        if not PRE_COUNTS_PATH.exists():
            return [("cột attempts.rec_attributed_at tồn tại & nullable", col_ok, str(cols)),
                    ("số dòng attempts không đổi", False, f"thiếu {PRE_COUNTS_PATH.name} và --expected-attempts")]
        exp = int(json.loads(PRE_COUNTS_PATH.read_text(encoding="utf-8"))["attempts"])
    cur = _row_counts()["attempts"]
    return [
        ("cột attempts.rec_attributed_at tồn tại & nullable", col_ok, str(cols)),
        ("số dòng attempts không đổi", cur == exp, f"expected={exp} cur={cur}"),
    ]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Pre/post/cleaned read-only DB checks for tracking migration")
    ap.add_argument("--phase", required=True, choices=("pre", "post", "cleaned", "post-attributed-at"))
    ap.add_argument("--expected-attempts", type=int, default=None, help="Override attempts row count for post-attributed-at")
    args = ap.parse_args()
    checks = _run_post_attributed_at(args.expected_attempts) if args.phase == "post-attributed-at" else {
        "pre": _run_pre, "post": _run_post, "cleaned": _run_cleaned
    }[args.phase]()
    all_ok = True
    for label, ok, detail in checks:
        tag = "PASS" if ok else "FAIL"
        print(f"[{tag}] {label} -> {detail}")
        if not ok:
            all_ok = False
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
