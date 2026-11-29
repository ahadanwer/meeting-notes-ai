from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from meeting_notes.core import CoreSettings


class Settings(CoreSettings):
    """Env vars are prefixed with ``NOTES_`` (e.g. ``NOTES_MODEL=anthropic:claude-sonnet-5-5``)."""

    model_config = SettingsConfigDict(
        env_prefix="NOTES_",
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
        populate_by_name=True,
    )

    model: str = Field("ollama:llama3.1:8b", description="Default model, as provider:model")
    max_notes_chars: int = Field(60_000, ge=100, description="Reject longer inputs (protects cost and context)")
    structured_output_attempts: int = Field(2, ge=1, le=5, description="Retries when a model returns invalid JSON")


@lru_cache
def get_settings() -> Settings:
    return Settings()
