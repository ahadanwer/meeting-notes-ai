"""Base settings shared by all projects (12-factor: configuration comes from env vars / ``.env``).

Projects subclass :class:`CoreSettings`, set their own ``env_prefix`` and add their own fields.
Models are chosen with LangChain's ``provider:model`` convention, e.g. ``ollama:llama3.1:8b`` or
``anthropic:claude-sonnet-5-5``. Provider API keys use each vendor's standard variable name.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, BaseModel, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class APISettings(BaseModel):
    api_keys: list[SecretStr] = Field(
        default_factory=list, description="If non-empty, every /v1 request must send one of these in X-API-Key"
    )
    cors_origins: list[str] = Field(default_factory=list)
    host: str = "0.0.0.0"  # noqa: S104 - container default; override for bare-metal
    port: int = 8000


class CoreSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", env_nested_delimiter="__", extra="ignore", populate_by_name=True
    )

    environment: Literal["dev", "test", "prod"] = "dev"
    log_level: str = "INFO"
    log_format: Literal["console", "json"] = "console"
    data_dir: Path = Path("var")

    # ---- model runtime ------------------------------------------------------------------------
    temperature: float | None = Field(None, ge=0, le=2)
    max_output_tokens: int = Field(4096, ge=64)
    llm_timeout_s: float = Field(120, gt=0)
    llm_max_retries: int = Field(2, ge=0, le=10)

    # ---- provider credentials (vendor-standard names; never logged) ----------------------------
    openai_api_key: SecretStr | None = Field(None, validation_alias=AliasChoices("OPENAI_API_KEY"))
    anthropic_api_key: SecretStr | None = Field(None, validation_alias=AliasChoices("ANTHROPIC_API_KEY"))
    google_api_key: SecretStr | None = Field(None, validation_alias=AliasChoices("GOOGLE_API_KEY", "GEMINI_API_KEY"))
    xai_api_key: SecretStr | None = Field(None, validation_alias=AliasChoices("XAI_API_KEY"))
    ollama_base_url: str = Field("http://localhost:11434", validation_alias=AliasChoices("OLLAMA_BASE_URL"))

    api: APISettings = Field(default_factory=APISettings)

    @field_validator("log_level")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.upper()
