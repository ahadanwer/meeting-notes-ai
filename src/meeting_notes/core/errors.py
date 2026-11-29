"""Error hierarchy. Interfaces (HTTP API / CLI) translate these in exactly one place."""

from __future__ import annotations


class AppError(Exception):
    """Base class for every error raised intentionally by the application."""

    code: str = "internal_error"
    http_status: int = 500

    def __init__(self, message: str, *, details: dict[str, object] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ConfigurationError(AppError):
    """Missing API key, unknown provider, malformed model spec, ..."""

    code = "configuration_error"
    http_status = 500


class ProviderError(AppError):
    """The model provider failed after retries."""

    code = "provider_error"
    http_status = 502


class InvalidInputError(AppError):
    code = "invalid_input"
    http_status = 422


class NotFoundError(AppError):
    code = "not_found"
    http_status = 404


class IndexNotReadyError(AppError):
    code = "index_not_ready"
    http_status = 409


class AgentError(AppError):
    """An agent could not finish (limits reached, invalid final output, ...)."""

    code = "agent_error"
    http_status = 500
