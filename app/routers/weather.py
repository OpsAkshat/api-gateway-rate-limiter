import httpx
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import JSONResponse
import redis.asyncio as redis

from app.core.config import settings
from app.core.redis_client import get_redis
from app.services.cache import get_cached, set_cache, CACHE_TTL

router = APIRouter(prefix="/api/weather", tags=["Weather"])

http_client = httpx.AsyncClient(base_url=settings.weather_service_url, timeout=5.0)

@router.get("/{city}")
async def get_weather(city: str, r: redis.Redis = Depends(get_redis)):
    cache_key = f"weather:{city.lower()}"

    cached = await get_cached(r, cache_key)
    if cached:
        return JSONResponse(
            content=cached,
            headers={
                "X-Cache":     "HIT",
                "X-Cache-TTL": str(await r.ttl(cache_key)),
            }
        )

    try:
        resp = await http_client.get(f"/weather/{city}")
        resp.raise_for_status()
        data = resp.json()
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Weather service timed out")
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"City '{city}' not found" if e.response.status_code == 404 else "Weather service error"
        )
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Weather service unreachable")

    await set_cache(r, cache_key, data, CACHE_TTL["weather"])
    return JSONResponse(content=data, headers={"X-Cache": "MISS"})