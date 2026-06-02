from aiogram import Router
from .messages import router as messages_router

# Осы папканың негізгі басты роутерін құрамыз
router = Router()

# Оған messages.py ішіндегі барлық хэндлерлерді тіркейміз
router.include_router(messages_router)