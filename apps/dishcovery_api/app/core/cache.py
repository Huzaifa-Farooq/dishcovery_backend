"""Small Redis cache layer.

Design goals:
- Redis is an optimisation, never a dependency: if it is down, the API still works.
- Keys are namespaced and versioned so a data reload can invalidate everything.
- Hit/miss counters are kept so the effect of the cache is measurable.
"""
import hashlib
import json
import logging
from typing import Any, Callable, Optional

import redis

from app.core.config import Settings

logger = logging.getLogger(__name__)
settings = Settings()

_client: Optional[redis.Redis] = None


def get_client() -> Optional[redis.Redis]:
    global _client
    if not settings.CACHE_ENABLED:
        return None
    if _client is None:
        _client = redis.Redis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=0.5,
            socket_timeout=0.5,
        )
    return _client


def make_key(namespace: str, **params: Any) -> str:
    payload = json.dumps(params, sort_keys=True, default=str)
    digest = hashlib.sha256(payload.encode()).hexdigest()[:16]
    return f"dishcovery:{settings.CACHE_VERSION}:{namespace}:{digest}"


def cached(key: str, ttl: int, compute) -> Any:
    client = get_client()
    if client is None:
        return compute()

    try:
        hit = client.get(key)
        if hit is not None:
            client.incr("dishcovery:stats:hits")
            return json.loads(hit)
        client.incr("dishcovery:stats:misses")
    except redis.RedisError as exc:
        logger.warning("Redis read failed, falling back to DB: %s", exc)
        return compute()

    value = compute()
    try:
        client.setex(key, ttl, json.dumps(value))
    except redis.RedisError as exc:
        logger.warning("Redis write failed: %s", exc)
    return value


def cache_stats() -> dict:
    client = get_client()
    if client is None:
        return {"enabled": False}
    try:
        hits = int(client.get("dishcovery:stats:hits") or 0)
        misses = int(client.get("dishcovery:stats:misses") or 0)
    except redis.RedisError:
        return {"enabled": True, "available": False}
    total = hits + misses
    return {
        "enabled": True,
        "available": True,
        "hits": hits,
        "misses": misses,
        "hit_rate": round(hits / total, 3) if total else None,
    }


def ping() -> bool:
    client = get_client()
    if client is None:
        return False
    try:
        return bool(client.ping())
    except redis.RedisError:
        return False