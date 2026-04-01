

from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

# force load .env
load_dotenv()



class Settings(BaseSettings):

    # =============================
    # APP
    # =============================

    APP_NAME: str
    APP_ENV: str
    DEBUG: bool

    HOST: str
    PORT: int

    # =============================
    # DATABASE
    # =============================

    DATABASE_URL: str
    SECRET_KEY: str

    # =============================
    # REDIS
    # =============================

    REDIS_HOST: str | None = None
    REDIS_PORT: int | None = None
    REDIS_DB: int | None = None
    REDIS_URL: str | None = None

    # =============================
    # OPENAI / AI
    # =============================

    OPENAI_API_KEY: str #| None = None

    # =============================
    # SMTP
    # =============================

    SMTP_HOST: str
    SMTP_PORT: int
    SMTP_USER: str
    SMTP_PASSWORD: str
    SMTP_FROM: str

    # =============================
    # FRONTEND
    # =============================

    FRONTEND_URL: str

    # =============================
    # LIVEKIT
    # =============================

    LIVEKIT_API_KEY: str
    LIVEKIT_API_SECRET: str
    LIVEKIT_URL: str

    # =============================
    # STORAGE
    # =============================

    STORAGE_BUCKET: str
    STORAGE_REGION: str

    # =============================
    # TRANSCRIPTION
    # =============================

    TRANSCRIPTION_PROVIDER: str

    # =============================
    # MEETINGS
    # =============================

    MEETING_MAX_PARTICIPANTS: int
    MEETING_DEFAULT_DURATION: int

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False
    )


settings = Settings()