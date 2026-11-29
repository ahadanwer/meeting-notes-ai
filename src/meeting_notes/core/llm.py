"""One entry point for creating chat and embedding models, on top of LangChain's standard
``init_chat_model`` / ``init_embeddings``. It adds:

* provider aliases: ``claude`` -> ``anthropic``, ``gemini``/``google`` -> ``google_genai``, ``grok`` -> ``xai``
* explicit credential injection from settings (no hidden global env reads, keys stay ``SecretStr``)
* the same timeout / retry / token-limit policy for every provider
* fail-fast validation with actionable messages
* thread-safe instance caching (clients hold connection pools: create once, reuse)
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Any, Final

from langchain.chat_models import init_chat_model
from langchain.embeddings import init_embeddings
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from pydantic import SecretStr

from .config import CoreSettings
from .errors import ConfigurationError

CHAT_PROVIDERS: Final = ("ollama", "openai", "anthropic", "google_genai", "xai")
EMBEDDING_PROVIDERS: Final = ("ollama", "openai", "google_genai")
PROVIDER_ALIASES: Final = {
    "local": "ollama",
    "gpt": "openai",
    "claude": "anthropic",
    "gemini": "google_genai",
    "google": "google_genai",
    "grok": "xai",
}
_KEYS: Final = {
    "openai": ("openai_api_key", "OPENAI_API_KEY"),
    "anthropic": ("anthropic_api_key", "ANTHROPIC_API_KEY"),
    "google_genai": ("google_api_key", "GOOGLE_API_KEY"),
    "xai": ("xai_api_key", "XAI_API_KEY"),
}


@dataclass(frozen=True, slots=True)
class ModelSpec:
    """``provider:model``. Only the first colon splits, so ``ollama:llama3.1:8b`` works."""

    provider: str
    model: str

    @classmethod
    def parse(cls, spec: str) -> ModelSpec:
        provider, sep, model = spec.strip().partition(":")
        if not sep or not provider or not model:
            raise ConfigurationError(
                f"Invalid model spec '{spec}'. Use 'provider:model', e.g. 'ollama:llama3.1:8b' "
                "or 'anthropic:claude-sonnet-5-5'."
            )
        return cls(PROVIDER_ALIASES.get(provider.lower(), provider.lower()), model)

    def __str__(self) -> str:
        return f"{self.provider}:{self.model}"


class ModelFactory:
    """Creates and caches models for one settings object. Inject it; don't use globals."""

    def __init__(self, settings: CoreSettings) -> None:
        self.settings = settings
        self._chat: dict[ModelSpec, BaseChatModel] = {}
        self._emb: dict[ModelSpec, Embeddings] = {}
        self._lock = threading.Lock()

    def chat(self, spec: str) -> BaseChatModel:
        parsed = ModelSpec.parse(spec)
        with self._lock:
            if parsed not in self._chat:
                self._chat[parsed] = self._build_chat(parsed)
            return self._chat[parsed]

    def embeddings(self, spec: str) -> Embeddings:
        parsed = ModelSpec.parse(spec)
        with self._lock:
            if parsed not in self._emb:
                self._emb[parsed] = self._build_embeddings(parsed)
            return self._emb[parsed]

    # ------------------------------------------------------------------------------------------
    def _api_key(self, provider: str) -> SecretStr:
        field, env = _KEYS[provider]
        key: SecretStr | None = getattr(self.settings, field)
        if key is None or not key.get_secret_value():
            raise ConfigurationError(
                f"Provider '{provider}' needs an API key: set {env} in the environment or .env",
                details={"provider": provider, "env_var": env},
            )
        return key

    def _build_chat(self, spec: ModelSpec) -> BaseChatModel:
        if spec.provider not in CHAT_PROVIDERS:
            raise ConfigurationError(
                f"Unsupported chat provider '{spec.provider}'. Supported: {', '.join(CHAT_PROVIDERS)}"
            )
        s = self.settings
        kw: dict[str, Any] = {}
        if s.temperature is not None:
            kw["temperature"] = s.temperature
        if spec.provider == "ollama":
            kw |= {
                "base_url": s.ollama_base_url,
                "num_predict": s.max_output_tokens,
                "client_kwargs": {"timeout": s.llm_timeout_s},
            }
        else:
            kw |= {
                "api_key": self._api_key(spec.provider),
                "max_retries": s.llm_max_retries,
                "timeout": s.llm_timeout_s,
                "max_tokens": s.max_output_tokens,
            }
        model = init_chat_model(spec.model, model_provider=spec.provider, **kw)
        if not isinstance(model, BaseChatModel):  # pragma: no cover
            raise ConfigurationError(f"Could not build chat model for {spec}")
        return model

    def _build_embeddings(self, spec: ModelSpec) -> Embeddings:
        if spec.provider not in EMBEDDING_PROVIDERS:
            raise ConfigurationError(
                f"'{spec.provider}' has no embedding API. Use one of: {', '.join(EMBEDDING_PROVIDERS)} "
                "(any chat provider can still be used to answer)."
            )
        kw: dict[str, Any] = (
            {"base_url": self.settings.ollama_base_url}
            if spec.provider == "ollama"
            else {"api_key": self._api_key(spec.provider)}
        )
        return init_embeddings(spec.model, provider=spec.provider, **kw)
