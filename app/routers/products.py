import httpx
from fastapi import APIRouter, HTTPException , Depends , Response
from fastapi.responses import JSONResponse 
import redis.asyncio as redis 
from app.core.config import settings 
from app.core.redis_client import get_redis 
from app.services.cache import get_cached, set_cache , invalidate_cache , CACHE_TTL 


router = APIRouter(prefix="/api/products", tags=["Products"])

#Single shared Async client 

http_client = httpx.AsyncClient(base_url=settings.products_service_url, timeout=5.0)

@router.get("")
async def get_products(response: Response, r: redis.Redis = Depends(get_redis)):

    cache_key = "products:all"

# try cache first 
    cached = await get_cached(r, cache_key)
    if cached:
        return JSONResponse(
            content=cached,
            headers={
                "X-Cache":     "HIT",
                "X-Cache-TTL": str(await r.ttl(cache_key)),
            }
        )


# cache miss 
    try: 
        resp = await http_client.get("/products")
        resp.raise_for_status()
        data = resp.json()
    except httpx.TimeoutException: 
        raise HTTPException(status_code=504, detail="Downstream service timed out") 
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail="Downstream error")
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Downstream service unreachable")

# storing in cache
    await set_cache(r, cache_key, data, CACHE_TTL["products_list"])
    return JSONResponse(content=data, headers={"X-Cache": "MISS"})


@router.get("/{product_id}")
async def get_product(product_id: str , response: Response, r: redis.Redis = Depends(get_redis)):
    cache_key = f"products:{product_id}"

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
        response = await http_client.get(f"/products/{product_id}")
        response.raise_for_status()
        data = response.json()
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Downstream service timed out")
    except httpx.HTTPException as e:
        raise HTTPException(
            status_code=e.response.status_code, 
            detail="Product not found" if e.response.status_code == 404 else "Downstream error"
        )
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Downstream service unreachable")    
    
    await set_cache(r, cache_key, data, CACHE_TTL["product_single"])
    return JSONResponse(content=data, headers={"X-Cache": "MISS"}) 

@router.delete("/{product_id}/cache")
async def invalidate_product_cache(product_id: str, r: redis.Redis = Depends(get_redis)): 
    """Inavlidate cache for a specific product - simulates a write/update event"""
    deleted = await invalidate_cache(r, f"products:{product_id}")
    return {
        "message": f"Cache invalidated for product {product_id}", 
        "keys_deleted": deleted 
    }
