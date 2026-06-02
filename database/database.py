import asyncio
import asyncpg

# PostgreSQL-ге қосылу мәліметтері (ConnectionString)
# Форматы: postgresql://пайдаланушы:пароль@хост:порт/база_аты
DATABASE_URL = "postgresql://postgres:123321@localhost:5432/yerzsat"

async def test_connection():
    """Базамен байланысты тексеруге арналған функция"""
    print("PostgreSQL-ге қосылу әрекеті жасалуда...")
    try:
        # Базаға қосылу пулын құрамыз
        pool = await asyncpg.create_pool(dsn=DATABASE_URL)
        
        # Пулдан бір байланысты алып, тест сұраныс жібереміз
        async with pool.acquire() as connection:
            # Базаның нұсқасын тексеру
            version = await connection.fetchval("SELECT version();")
            print("=========================================")
            print("Байланыс сәтті орнатылды!")
            print(f"PostgreSQL нұсқасы: {version}")
            print("=========================================")
            
        # Тексеріп болған соң пулды жабамыз
        await pool.close()
        
    except Exception as e:
        print("=========================================")
        print(f"Қателік орын алды! Базаға қосылу мүмкін болмады.")
        print(f"Қате сипаттамасы: {e}")
        print("=========================================")

# Файлды тура осы жерден іске қосқанда тексеру жұмыс істейді
if __name__ == "__main__":
    asyncio.run(test_connection())