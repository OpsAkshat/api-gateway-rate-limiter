from fastapi import FastAPI, Depends 
from app.core.redis_client import get_redis 
import redis.asyncio as redis 
from app.routers import gateway, products , weather
from app.middleware.rate_limiter import RateLimiterMiddleware 
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(title="API Gateway with Rate Limitng & Caching")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       # tighten this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[           # expose custom headers so browser JS can read them
        "X-Cache",
        "X-Cache-TTL",
        "X-RateLimit-Limit",
        "X-RateLimit-Remaining",
        "X-RateLimit-Window",
        "X-RateLimit-Tier",
        "Retry-After",
    ]
)


app.include_router(products.router)
app.include_router(weather.router)
app.include_router(gateway.router)

app.add_middleware(RateLimiterMiddleware)

@app.get("/health")
async def health_check(r: redis.Redis = Depends(get_redis)):
    try:
        pong = await r.ping()
        redis_status = "connected" if pong else "unreachable"
    except Exception as e:
        redis_status = f"error: {str(e)}"
   

    return{
        "status": "ok",
        "redis": redis_status,
    }

