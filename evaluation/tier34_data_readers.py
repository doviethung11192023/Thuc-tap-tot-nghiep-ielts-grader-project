"""Read-only Postgres readers and pseudonymization helpers for Tier 3 & Tier 4.

Reuses db_readonly_connection and lr_response_dataset HMAC pseudonymization so no
raw PII (learner_id, email) enters evaluation DataFrames.
"""
from pathlib import Path
from typing import Optional

import pandas as pd

from lr_response_dataset import MIN_NON_EMPTY, _pseudo, _salt

HERE = Path(__file__).resolve().parent
DEFAULT_EXCLUDED = HERE / "data" / "config" / "excluded_learners.txt"


def assert_not_simulated(df: Optional[pd.DataFrame], name: str = "dataset") -> None:
    """Block simulated logs from entering real-data Tier 3/4 evaluation reports."""
    if df is not None and "data_origin" in df.columns and (df["data_origin"] == "simulated").any():
        raise ValueError(f"{name}: phát hiện data_origin='simulated' trong chế độ dữ liệu thật.")


def load_excluded_pseudonyms(path: Path = DEFAULT_EXCLUDED) -> set[str]:
    """Read HMAC-pseudonymized learner_keys to exclude (internal/test accounts)."""
    if not path.exists():
        return set()
    out: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        val = line.split("#", 1)[0].strip()
        if val:
            out.add(val)
    return out


def table_exists(conn, name: str) -> bool:
    """Check if a public table exists in Postgres without raising."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT EXISTS (SELECT 1 FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_name = %s)",
            (name,),
        )
        return bool(cur.fetchone()[0])


def column_exists(conn, table: str, col: str) -> bool:
    """Check if a column exists on a public table in Postgres."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT EXISTS (SELECT 1 FROM information_schema.columns "
            "WHERE table_schema = 'public' AND table_name = %s AND column_name = %s)",
            (table, col),
        )
        return bool(cur.fetchone()[0])


def _pseudonymize_and_filter(df: pd.DataFrame, excluded: Optional[set[str]]) -> pd.DataFrame:
    if df.empty:
        df["learner_key"] = pd.Series(dtype=str)
        return df.drop(columns=["learner_id"], errors="ignore")
    salt = _salt()
    df = df.copy()
    df["learner_key"] = df.pop("learner_id").astype(str).map(lambda v: _pseudo(v, salt))
    excl = excluded if excluded is not None else load_excluded_pseudonyms()
    if excl:
        df = df[~df["learner_key"].isin(excl)].reset_index(drop=True)
    return df


def _read_sql_df(conn, sql: str) -> pd.DataFrame:
    with conn.cursor() as cur:
        cur.execute(sql)
        cols = [d[0] for d in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=cols)


def load_impressions(conn, excluded: Optional[set[str]] = None) -> Optional[pd.DataFrame]:
    """Load recommendation_impressions or return None when table does not exist."""
    if not table_exists(conn, "recommendation_impressions"):
        return None
    df = _read_sql_df(
        conn,
        "SELECT id::text AS id, learner_id::text AS learner_id, engine, algorithm_version, "
        "experiment_key, arm, priority_skill, weak_spot, items, context, list_hash, created_at "
        "FROM public.recommendation_impressions ORDER BY created_at",
    )
    if not df.empty:
        df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    return _pseudonymize_and_filter(df, excluded)


def load_rec_attempts(conn, excluded: Optional[set[str]] = None) -> Optional[pd.DataFrame]:
    """Load attempts with rec_impression_id/rec_rank, optional rec_attributed_at, and BR-38 non_empty."""
    if not (column_exists(conn, "attempts", "rec_impression_id") and column_exists(conn, "attempts", "rec_rank")):
        return None
    has_attr_at = column_exists(conn, "attempts", "rec_attributed_at")
    attr_sel = ", a.rec_attributed_at" if has_attr_at else ""
    sql = f"""
    SELECT a.id::text AS id, a.learner_id::text AS learner_id, a.test_id::text AS test_id,
           a.skill::text AS skill, a.mode::text AS mode, a.status::text AS status,
           a.started_at, a.submitted_at, ar.band::float AS band,
           a.rec_impression_id::text AS rec_impression_id, a.rec_rank{attr_sel},
           count(x.question_id) FILTER (WHERE coalesce(btrim(x.answer), '') <> '') AS non_empty
    FROM public.attempts a
    LEFT JOIN public.attempt_results ar ON ar.attempt_id = a.id
    LEFT JOIN public.answers x ON x.attempt_id = a.id
    GROUP BY a.id, a.learner_id, a.test_id, a.skill, a.mode, a.status,
             a.started_at, a.submitted_at, ar.band, a.rec_impression_id, a.rec_rank{attr_sel}
    ORDER BY a.started_at
    """
    df = _read_sql_df(conn, sql)
    if not has_attr_at:
        df["rec_attributed_at"] = pd.NaT
    if not df.empty:
        for col in ("started_at", "submitted_at", "rec_attributed_at"):
            df[col] = pd.to_datetime(df[col], utc=True)
        is_lr = df["skill"].isin(["listening", "reading"])
        df["is_valid_lr"] = (~is_lr) | (df["non_empty"].fillna(0) >= MIN_NON_EMPTY)
    else:
        df["rec_attributed_at"] = pd.to_datetime(df["rec_attributed_at"], utc=True)
    return _pseudonymize_and_filter(df, excluded)


def load_assignments(conn, excluded: Optional[set[str]] = None) -> Optional[pd.DataFrame]:
    """Load experiment_assignments or return None when table does not exist."""
    if not table_exists(conn, "experiment_assignments"):
        return None
    df = _read_sql_df(
        conn,
        "SELECT learner_id::text AS learner_id, experiment_key, arm, consent_at, assigned_at "
        "FROM public.experiment_assignments ORDER BY assigned_at",
    )
    if not df.empty:
        for col in ("consent_at", "assigned_at"):
            df[col] = pd.to_datetime(df[col], utc=True)
    return _pseudonymize_and_filter(df, excluded)


def load_target_type_answers(conn, excluded: Optional[set[str]] = None) -> Optional[pd.DataFrame]:
    """Load scored L/R answers joined with question_type and BR-38 validity flag."""
    if not (table_exists(conn, "answers") and table_exists(conn, "attempts")):
        return None
    sql = f"""
    WITH att AS (
      SELECT a.id, a.learner_id, a.test_id, a.skill::text AS skill, a.submitted_at,
             count(*) FILTER (WHERE coalesce(btrim(x.answer), '') <> '') AS non_empty
      FROM public.attempts a JOIN public.answers x ON x.attempt_id = a.id
      WHERE a.skill IN ('listening', 'reading') AND a.status = 'scored' AND a.submitted_at IS NOT NULL
      GROUP BY 1,2,3,4,5
    )
    SELECT att.learner_id::text AS learner_id, att.id::text AS attempt_id, att.test_id::text AS test_id,
           att.skill, att.submitted_at, x.question_id::text AS question_id,
           g.question_type::text AS question_type, (x.is_correct IS TRUE) AS is_correct,
           (att.non_empty >= {MIN_NON_EMPTY}) AS is_valid_lr
    FROM att
    JOIN public.answers x ON x.attempt_id = att.id
    JOIN public.questions q ON q.id = x.question_id
    JOIN public.question_groups g ON g.id = q.group_id
    WHERE att.non_empty >= {MIN_NON_EMPTY}
    ORDER BY att.submitted_at, q.number
    """
    df = _read_sql_df(conn, sql)
    if not df.empty:
        df["submitted_at"] = pd.to_datetime(df["submitted_at"], utc=True)
    return _pseudonymize_and_filter(df, excluded)
