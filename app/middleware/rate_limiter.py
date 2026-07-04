import time 
import redis.asyncio as redis 
from fastapi import Request , Response 
from starlette.middleware.base import BaseHTTPMiddleware 
from starlette.responses import JSONResponse 
from app.core.redis_client import get_redis 

RATE_LIMIT_TIERS = {
    "free":    { "requests": 5 , "window": 60},
    "pro" :    { "requests": 30, "window": 60},
    "default": { "requests": 10, "window": 60},
}


SLIDING_WINDOW_LUA = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local window_start = now - window 

-- Remove timestamps older than the window 
redis.call('ZREMRANGEBYSCORE', key, '-inf', window_start)
-- Count Requests still inside the window 
local count = redis.call('ZCARD', key)

if count < limit then 
    -- Add the current timestamp as a unique member 
    redis.call('ZADD', key, now, now .. '-' .. math.random(1000000))
    redis.call('EXPIRE', key, window)
    return {1, count + 1, limit}   -- allowed, current_count, limit
else
    return {0, count, limit}       -- denied,  current_count, limit
end    
"""

class RateLimiterMiddleware(BaseHTTPMiddleware): 
    def __init__(self, app):
        super().__init__(app)
        self._lua_sha = None 

    def _get_client_ip(self, request: Request) -> str:

        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded: 
            return forwarded.split(",")[0].strip()
        return request.client.host 
    
    def _get_tier(self, request: Request) -> str: 
        api_key = request.headers.get("X-API-key", "")
        if api_key.startswith("pro_"):
            return "pro" 
        elif api_key.startswith("pro"):
            return "pro" 
        elif api_key.startswith("free_"):
            return "free" 
        return "default" 
    
    async def _load_script(self, r: redis.Redis) -> str:
        """Load Lua script into Redis and cache its SHA for reuse."""
        if not self._lua_sha:
            self._lua_sha = await r.script_load(SLIDING_WINDOW_LUA)
        return self._lua_sha 

    
    async def dispatch(self, request: Request, call_next):

        if request.url.path in ["/health", "/docs", "/openapi.json", "/redoc"]:
            return await call_next(request) 
        r = get_redis() 
        ip = self._get_client_ip(request)
        tier = self._get_tier(request)
        config = RATE_LIMIT_TIERS[tier]

        limit = config["requests"] 
        window = config["window"] 
        now = time.time()
        key = f"rate_limit:{tier}:{ip}"

        try: 
            sha = await self._load_script(r)
            result = await r.evalsha(sha, 1, key, now, window, limit)
            allowed, current_count, req_limit = int(result[0]), int(result[1]), int(result[2])
        except Exception as e:
            # Fail open — if Redis is down, don't block traffic
            print(f"Rate limiter error: {e}")
            return await call_next(request)

        
        headers = {
            "X-RateLimit-Limit":     str(req_limit),
            "X-RateLimit-Remaining": str(max(0, req_limit - current_count)),
            "X-RateLimit-Window":    f"{window}s",
            "X-RateLimit-Tier":      tier,
        }

        if not allowed:
            headers["Retry-After"] = str(window)
            headers["Access-Control-Allow-Origin"] = "*"

            return JSONResponse(
                status_code=429,
                content={
                    "error": "Rate limit exceeded",
                    "tier": tier,
                    "limit": req_limit,
                    "window": f"{window} seconds",
                    "hint": "Add X-API-Key: pro_<key> header for higher limits"
                },
                headers=headers
            )

        response = await call_next(request)
        for k, v in headers.items():
            response.headers[k] = v
        return response