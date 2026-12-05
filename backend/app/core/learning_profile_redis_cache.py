"""Short-TTL Redis cache per learner for Learning Profile endpoints."""
import json
import logging
from typing import Any, Callable

from fastapi.concurrency import run_in_threadpool

logger = logging.getLogger(__name__)

PROFILE_REDIS_TTL_SECONDS = 45
_PROFILE_SLOTS = ("overview", "next-step", "streak-summary", "test-practice")


def _key(user_id: str, slot: str) -> str:
    return f"lp:v1:{user_id}:{slot}"


async def get_or_load_user_profile(
    redis: Any,
    user_id: str,
    slot: str,
    load: Callable[[], Any],
    ttl_seconds: int = PROFILE_REDIS_TTL_SECONDS,
) -> Any:
    """Read learner profile slice from Redis, falling back to threadpool compute on miss."""
    cache_key = _key(user_id, slot)
    if redis is not None:
        try:
            cached = await redis.get(cache_key)
            if cached is not None:
                return json.loads(cached)
        except Exception as exc:
            logger.warning("[Cache] Không đọc được %s: %s", cache_key, exc)

    data = await run_in_threadpool(load)
    if redis is not None and data is not None:
        try:
            await redis.setex(cache_key, ttl_seconds, json.dumps(data, default=str))
        except Exception as exc:
            logger.warning("[Cache] Không ghi được %s: %s", cache_key, exc)
    return data


async def invalidate_user_profile_redis(redis: Any, user_id: str) -> None:
    """Drop all cached Learning Profile slices for a learner after mutations/submissions."""
    if redis is None or not user_id:
        return
    keys = [_key(user_id, slot) for slot in _PROFILE_SLOTS]
    try:
        await redis.delete(*keys)
    except Exception as exc:
        logger.warning("[Cache] Không xoá được cache Learning Profile cho %s: %s", user_id, exc)
