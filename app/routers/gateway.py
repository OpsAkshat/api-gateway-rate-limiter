import time
import redis.asyncio as redis
from fastapi import APIRouter, Request, Depends
from app.core.redis_client import get_redis
from app.middleware.rate_limiter import RATE_LIMIT_TIERS

router = APIRouter(prefix="/api", tags=["Gateway"])

@router.get("/rate-limit/status")
async def rate_limit_status(request: Request, r: redis.Redis = Depends(get_redis)):
    """Check your current rate limit quota without consuming a rate-limited slot."""
    
    # Determine IP and tier
    forwarded = request.headers.get("X-Forwarded-For")
    ip = forwarded.split(",")[0].strip() if forwarded else request.client.host
    api_key = request.headers.get("X-API-Key", "")
    
    if api_key.startswith("pro_"):
        tier = "pro"
    elif api_key.startswith("free_"):
        tier = "free"
    else:
        tier = "default"

    config = RATE_LIMIT_TIERS[tier]
    limit  = config["requests"]
    window = config["window"]
    key    = f"rate_limit:{tier}:{ip}"
    now    = time.time()

    # Count valid requests in current window (read-only, no write)
    window_start = now - window
    await r.zremrangebyscore(key, "-inf", window_start)
    current_count = await r.zcard(key)
    remaining = max(0, limit - current_count)
    ttl = await r.ttl(key)

    return {
        "ip":            ip,
        "tier":          tier,
        "limit":         limit,
        "window":        f"{window} seconds",
        "used":          current_count,
        "remaining":     remaining,
        "resets_in":     f"{ttl}s" if ttl > 0 else "now",
        "tiers_available": {
            k: f"{v['requests']} req/{v['window']}s"
            for k, v in RATE_LIMIT_TIERS.items()
        }
    }

@router.get("/cache/status")
async def cache_status(r: redis.Redis = Depends(get_redis)):
    """Inspect what's currently cached."""
    cache_keys = await r.keys("products:*")
    weather_keys = await r.keys("weather:*")

    result = {}
    for key in cache_keys + weather_keys:
        ttl = await r.ttl(key)
        result[key] = {"ttl_remaining": f"{ttl}s"}

    return {
        "cached_keys": len(result),
        "entries": result
    }

s