"""Shared core used identically by every project in the *AI Four Tiers* series.

It is package-agnostic (relative imports only) so it can be synced between repositories verbatim.
Do not put project-specific code here.
"""

from .config import APISettings, CoreSettings
from .errors import (
    AgentError,
    AppError,
    ConfigurationError,
    IndexNotReadyError,
    InvalidInputError,
    NotFoundError,
    ProviderError,
)
from .llm import ModelFactory, ModelSpec
from .log import configure_logging, get_logger
from .observability import ModelUsage, RunMetrics, track_run

__all__ = [
    "APISettings",
    "AgentError",
    "AppError",
    "ConfigurationError",
    "CoreSettings",
    "IndexNotReadyError",
    "InvalidInputError",
    "ModelFactory",
    "ModelSpec",
    "ModelUsage",
    "NotFoundError",
    "ProviderError",
    "RunMetrics",
    "configure_logging",
    "get_logger",
    "track_run",
]
