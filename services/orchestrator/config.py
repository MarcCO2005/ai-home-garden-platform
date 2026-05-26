import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class OrchestratorSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_model_fast: str = "claude-haiku-4-5-20251001"
    llm_model_content: str = "claude-sonnet-4-6"
    seo_score_threshold: float = 60.0
    quality_score_threshold: float = 50.0


@lru_cache
def get_orchestrator_settings() -> OrchestratorSettings:
    return OrchestratorSettings()
