"""Build the L/R response dataset for learner-model evaluation (read-only, pseudonymized).

One row per answered question in a scored L/R attempt that passes BR-38 (>= 5 non-empty answers).
Learner ids are replaced by HMAC-SHA256 keys; the salt lives in evaluation/.salt (git-ignored).
"""
import hashlib
import hmac
import secrets
from pathlib import Path

import pandas as pd

from db_readonly_connection import query

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE / "data"
SALT_FILE = HERE / ".salt"
MIN_NON_EMPTY = 5          # BR-38, same as valid_study_day.MIN_LR_NON_EMPTY_ANSWERS
TEST_EMAIL_PATTERN = "(test|demo|seed|load|example|fake|qa|bot)"

SQL = f"""
WITH att AS (
  SELECT a.id, a.learner_id, a.test_id, a.skill::text skill, a.mode::text mode, a.submitted_at,
         count(*) FILTER (WHERE coalesce(btrim(x.answer), '') <> '') non_empty
  FROM attempts a JOIN answers x ON x.attempt_id = a.id
  WHERE a.skill IN ('listening','reading') AND a.status = 'scored' AND a.submitted_at IS NOT NULL
  GROUP BY 1,2,3,4,5,6)
SELECT att.learner_id::text learner_id, att.id::text attempt_id, att.test_id::text test_id, att.skill, att.mode,
       att.submitted_at, x.question_id::text question_id, q.number question_number,
       g.question_type::text question_type, (x.is_correct IS TRUE) is_correct,
       (coalesce(btrim(x.answer), '') = '') is_blank,
       (u.email ~* '{TEST_EMAIL_PATTERN}') looks_test_account
FROM att
JOIN answers x ON x.attempt_id = att.id
JOIN questions q ON q.id = x.question_id
JOIN question_groups g ON g.id = q.group_id
JOIN auth.users u ON u.id = att.learner_id
WHERE att.non_empty >= {MIN_NON_EMPTY}
ORDER BY att.submitted_at, q.number
"""


def _salt() -> bytes:
    if not SALT_FILE.exists():
        SALT_FILE.write_text(secrets.token_hex(32), encoding="utf-8")
    return SALT_FILE.read_text(encoding="utf-8").strip().encode()


def _pseudo(value: str, salt: bytes) -> str:
    return hmac.new(salt, value.encode(), hashlib.sha256).hexdigest()[:12]


def build(refresh: bool = False) -> pd.DataFrame:
    """Load from cache, or query the DB once and cache a pseudonymized parquet snapshot."""
    DATA_DIR.mkdir(exist_ok=True)
    cache = DATA_DIR / "lr_responses.parquet"
    if cache.exists() and not refresh:
        return pd.read_parquet(cache)
    salt = _salt()
    df = pd.DataFrame(query(SQL))
    df["learner_key"] = df.pop("learner_id").map(lambda v: _pseudo(v, salt))
    df["attempt_key"] = df.pop("attempt_id").map(lambda v: _pseudo(v, salt))
    df["submitted_at"] = pd.to_datetime(df["submitted_at"], utc=True)
    df["is_correct"] = df["is_correct"].astype(int)
    df = df.sort_values(["submitted_at", "attempt_key", "question_number"]).reset_index(drop=True)
    df.to_parquet(cache, index=False)
    return df


if __name__ == "__main__":
    d = build(refresh=True)
    print(d.groupby("skill").agg(answers=("is_correct", "size"), correct=("is_correct", "mean"),
                                 learners=("learner_key", "nunique"), attempts=("attempt_key", "nunique")))
    print("blank share:", round(d["is_blank"].mean(), 3), "| test-looking share:", round(d["looks_test_account"].mean(), 3))
