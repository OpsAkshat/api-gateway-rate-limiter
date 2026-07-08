import json 
from typing import Any 
import redis.asyncio as redis 

CACHE_TTL = {
    "products_list": 60,  #cache all products for 60 seconds 
    "product_single": 120, #cache inidividual product for 2 minutes
    "weather": 300,        # weather changes slowly, cache 5 minutes
}

async def get_cached(r: redis.Redis, key: str) -> Any | None: 
    try:
        data = await r.get(key)
        print(f"[Cache GET] key={key} | found={data is not None}")
        if data:
            parsed = json.loads(data)
            print("[Cache GET] parsed successfully")
            return parsed
    except Exception as e:
        print("[Cache GET error] key=" + key + " | error=" + str(e))
    return None


async def set_cache(r: redis.Redis, key: str, value: Any , ttl: int) -> None:
    
    try:
        await r.setex(key, ttl, json.dumps(value))
        print(f"[Cache SET] {key} | TTL: {ttl}s")   # debug line
    except Exception as e:
        print(f"[Cache SET error] {key}: {e}")




async def invalidate_cache(r: redis.Redis, pattern: str) -> int: 
    try:
        keys = await r.keys(pattern)
        if keys:
            return await r.delete(*keys)
    except Exception as e:
        print(f"[Cache INVALIDATE error] {pattern}: {e}")
    return 0