from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://mycroft:mycroft@localhost:5432/mycroft"
    SYNC_DATABASE_URL: str = "postgresql://mycroft:mycroft@localhost:5432/mycroft"
    REDIS_URL: str = "redis://localhost:6379/0"
    ANTHROPIC_API_KEY: str = ""
    LISTENNOTES_API_KEY: str = ""
    WHISPER_MODE: str = "api"  # "local" or "api"
    OPENAI_API_KEY: str = ""
    POLL_INTERVAL_HOURS: int = 6
    THEME_LOOKBACK_EPISODES: int = 50
    WEEKLY_SYNTHESIS_DAY: str = "monday"
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    AUDIO_STORAGE_PATH: str = "./audio_storage"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
