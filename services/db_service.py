import asyncpg
import json
import tiktoken
from config.settings import settings

# Токендерді санауға арналған код
encoding = tiktoken.get_encoding("cl100k_base")

def count_tokens(text: str) -> int:
    """Мәтіндегі токендер санын қауіпсіз есептейді"""
    if not isinstance(text, str):
        return 0
    return len(encoding.encode(text))

# --- PostgreSQL Байланыс пулы (Connection Pool) ---
async def create_db_pool():
    """PostgreSQL базасына асинхронды қосылу пулын құрады"""
    try:
        return await asyncpg.create_pool(dsn=settings.DATABASE_URL)
    except Exception as e:
        print(f"❌ Дерекқор пулын құру қатесі: {e}")
        return None

# --- Пайдаланушыларды басқару ---
async def save_user_to_db(pool, user_id: int, username: str, full_name: str):
    """Пайдаланушыны PostgreSQL базасына тіркейді"""
    if not pool:
        return
    try:
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO users (id, username, full_name, role)
                VALUES ($1, $2, $3, 'student')
                ON CONFLICT (id) DO UPDATE 
                SET username = $2, full_name = $3;
                """,
                user_id, username, full_name
            )
    except Exception as e:
        print(f"save_user_to_db қатесі: {e}")

# --- Чат тарихын (Контексті) басқару ---
async def get_chat_history(pool, chat_id: int) -> list:
    """PostgreSQL-ден пайдаланушының чат тарихын қауіпсіз жүктейді."""
    if not pool:
        return []
    try:
        async with pool.acquire() as conn:
            row = await conn.fetchrow("SELECT context FROM users WHERE id = $1", chat_id)
            if row and row['context'] is not None:
                context_data = row['context']
                if isinstance(context_data, str):
                    try:
                        return json.loads(context_data)
                    except json.JSONDecodeError:
                        return []
                if isinstance(context_data, list):
                    return context_data
            return []
    except Exception as e:
        print(f"get_chat_history қатесі: {e}")
        return []

async def save_chat_history(pool, chat_id: int, history: list):
    """Пайдаланушының чат тарихын қауіпсіз сақтайды"""
    if not pool:
        return
    if isinstance(history, list):
        history_json = json.dumps(history, ensure_ascii=False)
    else:
        history_json = str(history)
        history = []

    try:
        async with pool.acquire() as conn:
            try:
                await conn.execute("UPDATE users SET context = $2 WHERE id = $1;", chat_id, history_json)
            except Exception:
                await conn.execute("UPDATE users SET context = $2 WHERE id = $1;", chat_id, history)
    except Exception as db_err:
        print(f"save_chat_history қатесі: {db_err}")

# --- 13-ТАПСЫРМА: ГИБРИДТІ РЕЖИМ ПРИВАТТЫЛЫҚ ФУНКЦИЯЛАРЫ ---
async def toggle_user_privacy(pool, user_id: int) -> bool:
    """Пайдаланушының приваттылық режимін ауыстырады (True/False) және жаңа күйді қайтарады"""
    if not pool:
        return False
    try:
        async with pool.acquire() as conn:
            current_status = await conn.fetchval("SELECT is_private FROM users WHERE id = $1", user_id)
            if current_status is None:
                current_status = False
            
            new_status = not current_status
            await conn.execute("UPDATE users SET is_private = $1 WHERE id = $2", new_status, user_id)
            return new_status
    except Exception as e:
        print(f"toggle_user_privacy қатесі: {e}")
        return False

async def is_user_private(pool, user_id: int) -> bool:
    """Пайдаланушының қазір приватты (Ollama) режимде отырғанын тексереді"""
    if not pool:
        return False
    try:
        async with pool.acquire() as conn:
            status = await conn.fetchval("SELECT is_private FROM users WHERE id = $1", user_id)
            return bool(status)
    except Exception as e:
        print(f"is_user_private қатесі: {e}")
        return False