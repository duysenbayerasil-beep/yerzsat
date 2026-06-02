import asyncio
from aiogram import Bot, Dispatcher
from config.settings import settings
from handlers import router as main_router  # Жеке messages емес, жалпы папкадан шақырамыз
from services.db_service import create_db_pool

async def main():
    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher()

    # Постгри пул құру
    db_pool = await create_db_pool()
    
    # Пулды диспетчерге тіркеу
    dp["db_pool"] = db_pool

    # Хэндлерлер папкасының басты роутерін тіркейміз
    dp.include_router(main_router)

    print("🚀 Бот және PostgreSQL сәтті іске қосылды! Дауыстық хабарламалар дайын.")
    
    try:
        await dp.start_polling(bot)
    finally:
        await db_pool.close()

if __name__ == "__main__":
    asyncio.run(main())