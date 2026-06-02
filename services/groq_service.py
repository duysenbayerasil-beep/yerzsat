import os
from groq import AsyncGroq
from config.settings import settings

# Groq клиентін инициализациялау (сізде бұл жол бар шығар)
groq_client = AsyncGroq(api_key=settings.GROQ_API_KEY)

class GroqService:
    # Мәтіндік функцияларыңыз осы жерде тұра береді...

    @staticmethod
    async def speech_to_text(file_path: str) -> str:
        """Дауыстық файлды Groq Whisper моделі арқылы мәтінге аударады"""
        try:
            if not os.path.exists(file_path):
                return "Қате: Дауыс файлы табылмады."

            # Файлды ашып, Groq-тың Whisper моделіне жібереміз
            with open(file_path, "rb") as file:
                translation = await groq_client.audio.transcriptions.create(
                    file=file,
                    model="whisper-large-v3", # Дауысты танитын ең мықты модель
                    prompt="Specify context if needed", # Тану сапасын арттыру үшін
                    response_format="text"
                )
            
            # Жұмыс біткен соң компьютерде тұрған уақытша файлды өшіреміз
            os.remove(file_path)
            return translation
            
        except Exception as e:
            print(f"Whisper-де қате шықты: {e}")
            if os.path.exists(file_path):
                os.remove(file_path)
            return "Кешіріңіз, дауысыңызды тани алмадым."