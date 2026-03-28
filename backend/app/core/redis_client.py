import json
from typing import Optional

import redis.asyncio as aioredis
from config import settings


class RedisClient:
    def __init__(self):
        self.client = None

    async def connect(self):
        self.client = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )

    async def disconnect(self):
        if self.client:
            await self.client.close()

    async def set_json(self, key: str, value: dict, expire: int = 3600):
        await self.client.set(key, json.dumps(value), ex=expire)

    async def get_json(self, key: str) -> Optional[dict]:
        data = await self.client.get(key)
        if data:
            return json.loads(data)
        return None

    async def delete(self, key: str):
        await self.client.delete(key)

    async def set_agent_state(self, session_id: str, state: dict):
        key = f"agent:session:{session_id}"
        await self.set_json(key, state, expire=7200)

    async def get_agent_state(self, session_id: str) -> Optional[dict]:
        key = f"agent:session:{session_id}"
        return await self.get_json(key)

    async def cache_token(self, user_id: str, connection: str, token_data: dict, ttl: int):
        key = f"token:{user_id}:{connection}"
        await self.set_json(key, token_data, expire=ttl)

    async def get_cached_token(self, user_id: str, connection: str) -> Optional[dict]:
        key = f"token:{user_id}:{connection}"
        return await self.get_json(key)

    async def invalidate_token(self, user_id: str, connection: str):
        key = f"token:{user_id}:{connection}"
        await self.delete(key)


redis_client = RedisClient()