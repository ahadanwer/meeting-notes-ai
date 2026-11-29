"""Deterministic fake chat model: scripted responses, supports tools and structured output.
Lets unit tests exercise real chains/agents without network calls or API keys."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable, RunnableLambda
from pydantic import BaseModel, Field


class FakeChatModel(BaseChatModel):
    responses: list[Any] = Field(default_factory=list)
    """Queue of AIMessage | BaseModel | dict | str | Exception, consumed in order."""
    calls: list[Any] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "fake"

    def _next(self) -> Any:
        if not self.responses:
            raise AssertionError("FakeChatModel ran out of scripted responses")
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        self.calls.append(messages)
        item = self._next()
        msg = item if isinstance(item, AIMessage) else AIMessage(content=str(item))
        return ChatResult(generations=[ChatGeneration(message=msg)])

    def bind_tools(self, tools: Sequence[Any], **kwargs: Any) -> Runnable[Any, Any]:  # type: ignore[override]
        return self

    def with_structured_output(self, schema: Any, **kwargs: Any) -> Runnable[Any, Any]:  # type: ignore[override]
        def run(value: Any) -> Any:
            self.calls.append(value)
            item = self._next()
            if isinstance(item, BaseModel):
                return item
            return schema.model_validate(item)

        return RunnableLambda(run)


class FakeFactory:
    """Stands in for ModelFactory: returns fakes by spec."""

    def __init__(self, models: dict[str, FakeChatModel] | None = None, default: FakeChatModel | None = None):
        self.models = models or {}
        self.default = default
        self.requested: list[str] = []

    def chat(self, spec: str) -> FakeChatModel:
        self.requested.append(spec)
        if spec in self.models:
            return self.models[spec]
        if self.default is None:
            raise KeyError(spec)
        return self.default
