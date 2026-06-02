from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    BOT_TOKEN: str  # Осы жерде де дәл "BOT_TOKEN" деп тұруы керек
    DATABASE_URL: str
    GROQ_API_KEY: str

    class Config:
        env_file = ".env"

settings = Settings()