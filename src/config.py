"""
Centralized application configuration, loaded from environment variables.

All runtime configuration must flow through this module so credentials and
tunables are never hardcoded elsewhere in the codebase.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- AI provider selection ---
    ai_provider: Literal["anthropic", "openai", "gemini"] = Field(default="anthropic")
    anthropic_api_key: str = Field(default="")
    openai_api_key: str = Field(default="")
    google_api_key: str = Field(default="")
    ai_model: str = Field(default="claude-sonnet-4-6")

    # --- Database ---
    database_url: str = Field(default="postgresql://user:password@localhost:5432/data_engine")

    # --- API security ---
    api_key: str = Field(default="")

    # --- Processing tunables ---
    max_upload_size_mb: int = Field(default=10)
    batch_size: int = Field(default=20)
    max_llm_retries: int = Field(default=3)
    llm_retry_backoff_seconds: float = Field(default=2.0)

    # --- Logging ---
    log_level: str = Field(default="INFO")


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (loaded once per process)."""
    return Settings()
