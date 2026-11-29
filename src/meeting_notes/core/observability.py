"""Per-run metrics: latency and token usage per model, for every provider.

Token counts come from LangChain's standard ``usage_metadata``. Tracing is delegated to LangSmith via
LangChain's standard env vars (``LANGSMITH_TRACING=true``, ``LANGSMITH_API_KEY``) - no code changes needed.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager

from langchain_core.callbacks import get_usage_metadata_callback
from pydantic import BaseModel, Field


class ModelUsage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0


class RunMetrics(BaseModel):
    latency_ms: int = 0
    usage: dict[str, ModelUsage] = Field(default_factory=dict, description="Token usage keyed by model name")

    @property
    def total_tokens(self) -> int:
        return sum(u.total_tokens for u in self.usage.values())


@contextmanager
def track_run() -> Iterator[RunMetrics]:
    """``with track_run() as metrics: ...`` - metrics are filled in when the block exits."""
    metrics = RunMetrics()
    start = time.perf_counter()
    with get_usage_metadata_callback() as cb:
        try:
            yield metrics
        finally:
            metrics.latency_ms = int((time.perf_counter() - start) * 1000)
            metrics.usage = {
                model: ModelUsage(
                    input_tokens=u.get("input_tokens", 0),
                    output_tokens=u.get("output_tokens", 0),
                    total_tokens=u.get("total_tokens", 0),
                )
                for model, u in cb.usage_metadata.items()
            }
