import json 
from typing import Any 
import redis.asyncio as redis 

CACHE_TTL = {
    "products_list": 60,  #cache all products for 60 seconds 
    "product_single": 120, #cache inidividual product for 2 minutes
}

async def get_cached(r: redis.Redis, key: str) -> Any | None: 
    data = await r.get(key)
    if data: 
        return json.loads(data)
    return None 

async def set_cache(r: redis.Redis, key: str, value: Any , ttl: int) -> None:
    await r.setex(key, ttl, json.dumps(value))

async def invalidate_cache(r: redis.Redis, pattern: str) -> int: 
    """Delete all keys matching a patterm . Returns count of deleted keys."""
    keys = await r.keys(pattern)
    if keys:
        return await r.delete(*keys)
    return 0