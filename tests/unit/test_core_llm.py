import pytest
from pydantic import SecretStr

from meeting_notes.config import Settings
from meeting_notes.core import ConfigurationError, ModelFactory, ModelSpec


@pytest.mark.parametrize(
    ("spec", "provider", "model"),
    [
        ("ollama:llama3.1:8b", "ollama", "llama3.1:8b"),
        ("claude:claude-sonnet-5-5", "anthropic", "claude-sonnet-5-5"),
        ("gemini:gemini-2.5-flash", "google_genai", "gemini-2.5-flash"),
        ("grok:grok-4", "xai", "grok-4"),
        ("OpenAI:gpt-5-mini", "openai", "gpt-5-mini"),
    ],
)
def test_spec_parsing_and_aliases(spec: str, provider: str, model: str) -> None:
    parsed = ModelSpec.parse(spec)
    assert (parsed.provider, parsed.model) == (provider, model)


@pytest.mark.parametrize("bad", ["", "llama3", ":x", "ollama:"])
def test_invalid_spec(bad: str) -> None:
    with pytest.raises(ConfigurationError):
        ModelSpec.parse(bad)


def test_missing_key_is_actionable() -> None:
    factory = ModelFactory(Settings(_env_file=None, openai_api_key=None))
    with pytest.raises(ConfigurationError, match="OPENAI_API_KEY"):
        factory.chat("openai:gpt-5-mini")


def test_unsupported_provider() -> None:
    with pytest.raises(ConfigurationError, match="Unsupported"):
        ModelFactory(Settings(_env_file=None)).chat("acme:model")


def test_all_providers_build_and_cache() -> None:
    key = SecretStr("test-key")
    settings = Settings(_env_file=None, openai_api_key=key, anthropic_api_key=key, google_api_key=key, xai_api_key=key)
    factory = ModelFactory(settings)
    for spec in [
        "ollama:llama3.1:8b",
        "openai:gpt-5-mini",
        "anthropic:claude-sonnet-5-5",
        "google_genai:gemini-2.5-flash",
        "xai:grok-4",
    ]:
        model = factory.chat(spec)
        assert factory.chat(spec) is model  # cached


def test_embeddings_rejected_for_providers_without_api() -> None:
    with pytest.raises(ConfigurationError, match="no embedding API"):
        ModelFactory(Settings(_env_file=None)).embeddings("anthropic:claude-sonnet-5-5")
