import time
from aiogram import BaseMiddleware
from aiogram.types import Message
from services.redis_service import redis_client
from config.settings import settings

class RateLimitMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: Message, data):
        if not event.from_user:
            return await handler(event, data)
            
        user_id = event.from_user.id
        chat_id = event.chat.id
        now = time.time()
        
        # 1. Per-User Limit тексеру
        user_key = f"rl:user:{user_id}"
        if not await self._check_bucket(user_key, settings.RATE_LIMIT_USER, 60, now):
            await event.answer("⚠️ Тым жиі жазасыз! Минутына 10 сұраныс қана рұқсат.")
            return

        # 2. Per-Chat Limit тексеру
        chat_key = f"rl:chat:{chat_id}"
        if not await self._check_bucket(chat_key, settings.RATE_LIMIT_CHAT, 60, now):
            await event.answer("⚠️ Чатта сұраныс лимиті бітті! Минутына 50 сұраныс қана рұқсат.")
            return

        return await handler(event, data)

    async def _check_bucket(self, key: str, capacity: int, period: int, now: float) -> bool:
        pipe = redis_client.pipeline()
        await pipe.get(f"{key}:tokens")
        await pipe.get(f"{key}:last_updated")
        res_tokens, res_time = await pipe.execute()
        
        tokens = float(res_tokens) if res_tokens else float(capacity)
        last_updated = float(res_time) if res_time else now
        
        # Токендерді уақытқа байланысты қалпына келтіру
        elapsed = now - last_updated
        tokens = min(capacity, tokens + elapsed * (capacity / period))
        
        if tokens >= 1:
            pipe.set(f"{key}:tokens", tokens - 1)
            pipe.set(f"{key}:last_updated", now)
            await pipe.execute()
            return True
        return False