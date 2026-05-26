import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"
    api_key: str = "dev-secret-key"
    database_url: str = os.environ.get(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:changeme@db.drspefytlqtkingxgndi.supabase.co:5432/postgres",
    )
    redis_url: str = "redis://localhost:6379/0"
    version: str = "0.1.0"


@lru_cache
def get_settings() -> Settings:
    return Settings()
