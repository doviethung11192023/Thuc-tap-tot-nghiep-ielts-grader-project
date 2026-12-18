"""Ghi nhận impression gợi ý bất đồng bộ và fail-open để không làm chậm dashboard."""
import logging
import threading
from concurrent.futures import Future, ThreadPoolExecutor, wait
from typing import Any, Optional

from app.db.supabase import db

from .impression_id_builder import impression_id, list_hash, normalize_items
from .tracking_settings import is_logging_enabled

logger = logging.getLogger(__name__)

# Ghi rõ commit gốc của luật gợi ý; cần tăng phiên bản này mỗi khi đổi ngưỡng/trọng số Engine A/B.
ALGORITHM_VERSION = {
    "next_step": "next_step@4a21ea5",
    "roadmap": "roadmap@4a21ea5",
}

_EXECUTOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="rec-impr-log")
_pending_lock = threading.Lock()
_pending_futures: set[Future[Any]] = set()


def flush_pending_writes(timeout: float = 5.0) -> None:
    """Chờ các tác vụ ghi bất đồng bộ đang chạy hoàn tất (chủ yếu phục vụ kiểm thử xác định)."""
    with _pending_lock:
        snapshot = list(_pending_futures)
    if snapshot:
        wait(snapshot, timeout=timeout)


def _extract_metadata(
    engine: str,
    payload: dict[str, Any],
    context_extra: Optional[dict[str, Any]],
) -> tuple[Optional[str], Any, dict[str, Any]]:
    extra = context_extra or {}
    if engine == "next_step":
        context = {
            "bands": extra.get("bands") or {},
            "gaps": extra.get("gaps") or {},
            "days_left": payload.get("exam_days_left"),
            "n_attempts": extra.get("n_attempts"),
        }
        return payload.get("priority_skill"), payload.get("weak_spot"), context

    rm = payload.get("roadmap") or {}
    diag = payload.get("skill_diagnostics") or {}
    bands = {sk: info.get("current_band") for sk, info in diag.items() if isinstance(info, dict)}
    gaps = {sk: info.get("gap") for sk, info in diag.items() if isinstance(info, dict)}
    n_attempts = sum(int(info.get("attempts_count") or 0) for info in diag.values() if isinstance(info, dict))
    weak_spot = {"label": rm.get("weakest_area"), "evidence": rm.get("evidence_summary")}
    context = {
        "bands": bands,
        "gaps": gaps,
        "days_left": (rm.get("weekly_pacing") or {}).get("days_remaining"),
        "n_attempts": n_attempts,
    }
    return rm.get("priority_skill"), weak_spot, context


def _write_impression(row: dict[str, Any]) -> None:
    try:
        db().table("recommendation_impressions").upsert(
            row, on_conflict="id", ignore_duplicates=True
        ).execute()
    except Exception as exc:
        logger.warning("Không ghi được recommendation_impression id=%s: %s", row.get("id"), exc)


def log_impression(
    user_id: str,
    engine: str,
    payload: dict[str, Any],
    context_extra: Optional[dict[str, Any]] = None,
    experiment_key: Optional[str] = None,
    arm: Optional[str] = None,
) -> Optional[str]:
    """Trả về impression_id ngay và đẩy việc upsert xuống thread pool nếu cờ đang bật."""
    if not is_logging_enabled():
        return None
    items = normalize_items(engine, payload)
    if not items:
        return None

    h_val = list_hash(engine, items)
    imp_id = impression_id(str(user_id), engine, h_val)
    priority_skill, weak_spot, context = _extract_metadata(engine, payload, context_extra)
    row = {
        "id": imp_id,
        "learner_id": str(user_id),
        "engine": engine,
        "algorithm_version": ALGORITHM_VERSION.get(engine, f"{engine}@4a21ea5"),
        "experiment_key": experiment_key,
        "arm": arm,
        "priority_skill": priority_skill,
        "weak_spot": weak_spot,
        "items": items,
        "context": context,
        "list_hash": h_val,
    }

    fut = _EXECUTOR.submit(_write_impression, row)
    with _pending_lock:
        _pending_futures.add(fut)
    fut.add_done_callback(lambda f: _pending_futures.discard(f))
    return imp_id


def attach_roadmap_links(roadmap_bundle: dict[str, Any], imp_id: Optional[str]) -> None:
    """Gắn &rec=<id>&rank=<n> vào link bài gợi ý ở Engine B khi đã có impression_id."""
    if not imp_id or not isinstance(roadmap_bundle, dict):
        return
    tests = (roadmap_bundle.get("roadmap") or {}).get("recommended_tests") or []
    for rank, item in enumerate(tests, start=1):
        if not isinstance(item, dict) or item.get("action_type") != "link":
            continue
        link = item.get("link")
        if not link:
            continue
        sep = "&" if "?" in link else "?"
        item["link"] = f"{link}{sep}rec={imp_id}&rank={rank}"
