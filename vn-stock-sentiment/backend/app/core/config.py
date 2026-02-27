from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/vn_sentiment"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # LLM
    LLM_PROVIDER: Literal["gemini", "claude"] = "gemini"
    GEMINI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    LLM_MODEL_GEMINI: str = "gemini-1.5-flash"
    LLM_MODEL_CLAUDE: str = "claude-3-haiku-20240307"

    # Celery beat
    FETCH_INTERVAL_MINUTES: int = 30

    # App
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"

    # CORS origins (comma-separated)
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]


settings = Settings()
