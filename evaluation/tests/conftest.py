"""Pytest session guard ensuring evaluation data and reports stay untouched."""
from pathlib import Path

import pytest

EVAL_DIR = Path(__file__).resolve().parent.parent
GUARDED_DIRS = (
    EVAL_DIR / "data" / "vignettes",
    EVAL_DIR / "data" / "vignettes_frozen_2026-12-18",
    EVAL_DIR / "data" / "expert",
    EVAL_DIR / "data" / "simulated_t34",
    EVAL_DIR / "reports",
)


def _snapshot_mtimes() -> dict[str, int]:
    snap: dict[str, int] = {}
    for base in GUARDED_DIRS:
        if base.exists():
            for p in sorted(base.rglob("*")):
                if p.is_file():
                    snap[str(p)] = p.stat().st_mtime_ns
    return snap


@pytest.fixture(scope="session", autouse=True)
def guard_evaluation_artifacts_mtime():
    """Record mtime of all frozen/expert/report files before pytest and assert unchanged after."""
    before = _snapshot_mtimes()
    yield
    after = _snapshot_mtimes()
    changed = [k for k in sorted(set(before) | set(after)) if before.get(k) != after.get(k)]
    assert not changed, f"Tests modified guarded artifacts: {changed}"
