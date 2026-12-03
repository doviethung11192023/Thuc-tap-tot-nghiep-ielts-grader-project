"""Isolated quota, concurrency lock & NullRedisCache-safe fallback for MoonBot Site Guide."""
import threading
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

_local_lock = threading.Lock()
_local_quota: Dict[str, List[float]] = {}
_MAX_MEM_USERS = 2000


def _is_redis_usable(rc: Any) -> bool:
    return rc is not None and type(rc).__name__ != "NullRedisCache"


def _hour_bucket_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d%H")


async def acquire_guide_lock(redis_client: Any, user_id: str) -> bool:
    """Prevent duplicate parallel Site Guide streams from the same user."""
    key = f"guide:lock:{user_id}"
    try:
        if _is_redis_usable(redis_client):
            return bool(await redis_client.set(key, "1", ex=30, nx=True))
    except Exception:
        pass
    return True


async def release_guide_lock(redis_client: Any, user_id: str) -> None:
    try:
        if _is_redis_usable(redis_client):
            await redis_client.delete(f"guide:lock:{user_id}")
    except Exception:
        pass


async def consume_guide_quota(redis_client: Any, user_id: str, hourly_limit: int = 30) -> Tuple[bool, Dict[str, Any]]:
    """Consume 1 Site Guide hourly turn (Redis primary, bounded in-memory fallback)."""
    key = f"guide:quota:{user_id}:{_hour_bucket_utc()}"
    try:
        if _is_redis_usable(redis_client):
            used = int(await redis_client.incr(key))
            if used == 1:
                await redis_client.expire(key, 3700)
            if used > hourly_limit:
                await redis_client.decr(key)
                return False, {"limit": hourly_limit, "used": hourly_limit, "remaining": 0}
            return True, {"limit": hourly_limit, "used": used, "remaining": max(0, hourly_limit - used)}
    except Exception:
        pass

    now = datetime.now(timezone.utc).timestamp()
    with _local_lock:
        if user_id not in _local_quota and len(_local_quota) >= _MAX_MEM_USERS:
            _local_quota.clear()
        recent = [ts for ts in _local_quota.get(user_id, []) if now - ts < 3600]
        if len(recent) >= hourly_limit:
            _local_quota[user_id] = recent
            return False, {"limit": hourly_limit, "used": hourly_limit, "remaining": 0}
        recent.append(now)
        _local_quota[user_id] = recent
        return True, {"limit": hourly_limit, "used": len(recent), "remaining": max(0, hourly_limit - len(recent))}
