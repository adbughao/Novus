import hashlib

from fastapi import HTTPException
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.config import settings


async def enforce_limit(scope: str, identity: str, limit: int, seconds: int) -> None:
    digest = hashlib.sha256(identity.casefold().encode()).hexdigest()
    key = f"rate:{scope}:{digest}"
    client = Redis.from_url(settings.valkey_url)
    try:
        count = await client.eval("""
            local count = redis.call('INCR', KEYS[1])
            if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
            return count
        """, 1, key, seconds)
    except RedisError as exc:
        raise HTTPException(status_code=503, detail="Rate limiter unavailable") from exc
    finally:
        await client.aclose()
    if count > limit:
        raise HTTPException(status_code=429, detail="Too many requests", headers={"Retry-After": str(seconds)})
