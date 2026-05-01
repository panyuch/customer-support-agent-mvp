from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "客服工单自动分流与回复 MVP"
    database_url: str = "sqlite:///./support_agent.db"
    auto_send_threshold: float = 0.88
    review_threshold: float = 0.65
    allow_auto_send: bool = False
    default_language: str = "zh-CN"

    # template = offline deterministic draft replies; openai = optional LLM reply provider.
    llm_provider: str = "template"
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-5.2"


@lru_cache
def get_settings() -> Settings:
    return Settings()
