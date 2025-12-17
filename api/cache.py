import redis
import json
from typing import Optional, List
from config import get_settings

settings = get_settings()

# Redis client
redis_client = redis.from_url(settings.redis_url, decode_responses=True)

# Cache key patterns
FLAG_CACHE_KEY = "flags:{env}"
FLAG_CACHE_TTL = 60  # 60 seconds


def get_cached_flags(env: str) -> Optional[List[dict]]:
    """Get flags from cache for specific environment."""
    try:
        cached = redis_client.get(FLAG_CACHE_KEY.format(env=env))
        if cached:
            return json.loads(cached)
    except Exception:
        pass
    return None


def set_cached_flags(env: str, flags: List[dict]) -> None:
    """Set flags in cache for specific environment."""
    try:
        redis_client.setex(
            FLAG_CACHE_KEY.format(env=env),
            FLAG_CACHE_TTL,
            json.dumps(flags)
        )
    except Exception:
        pass


def invalidate_flags_cache(env: Optional[str] = None) -> None:
    """Invalidate flags cache. If env is None, invalidate all environments."""
    try:
        if env:
            redis_client.delete(FLAG_CACHE_KEY.format(env=env))
        else:
            # Invalidate all environments
            for e in ["dev", "staging", "prod"]:
                redis_client.delete(FLAG_CACHE_KEY.format(env=e))
    except Exception:
        pass
