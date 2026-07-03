import redis.asyncio as redis 
from app.core.config import settings 

redis_Pool = redis.ConnectionPool(
    host=settings.redis_host,
    port=settings.redis_port,
    db=settings.redis_db,
    decode_responses=True,
    max_connections=50,
)

def get_redis() -> redis.Redis:
    return redis.Redis(connection_pool=redis_Pool)


