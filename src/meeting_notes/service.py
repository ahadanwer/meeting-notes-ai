"""Application service: all business logic lives here; API and CLI are thin adapters over it."""

from __future__ import annotations

import asyncio

from langchain_core.exceptions import OutputParserException
from langchain_core.runnables import Runnable
from pydantic import ValidationError

from meeting_notes.config import Settings
from meeting_notes.core import InvalidInputError, ModelFactory, ProviderError, RunMetrics, get_logger, track_run
from meeting_notes.prompts import EMAIL_PROMPT, PROMPT_VERSION, SUMMARY_PROMPT
from meeting_notes.render import recap_to_markdown
from meeting_notes.schemas import (
    CompareResponse,
    CompareResult,
    EmailResponse,
    FollowUpEmail,
    MeetingRecap,
    SummarizeResponse,
)

log = get_logger(__name__)
_PARSE_ERRORS = (OutputParserException, ValidationError, ValueError)


class MeetingNotesService:
    def __init__(self, settings: Settings, models: ModelFactory) -> None:
        self.settings = settings
        self.models = models

    @classmethod
    def from_settings(cls, settings: Settings) -> MeetingNotesService:
        return cls(settings, ModelFactory(settings))

    def _structured(self, spec: str, prompt: Runnable, schema: type) -> Runnable:  # type: ignore[type-arg]
        llm = self.models.chat(spec).with_structured_output(schema)
        return (prompt | llm).with_retry(
            retry_if_exception_type=_PARSE_ERRORS,
            stop_after_attempt=self.settings.structured_output_attempts,
        )

    def _validate_notes(self, notes: str) -> str:
        notes = notes.strip()
        if len(notes) < 20:
            raise InvalidInputError("Notes are too short to summarise (minimum 20 characters).")
        if len(notes) > self.settings.max_notes_chars:
            raise InvalidInputError(
                f"Notes are {len(notes):,} characters; the limit is {self.settings.max_notes_chars:,}.",
                details={"limit": self.settings.max_notes_chars},
            )
        return notes

    async def summarize(self, notes: str, model: str | None = None) -> SummarizeResponse:
        spec = model or self.settings.model
        notes = self._validate_notes(notes)
        chain = self._structured(spec, SUMMARY_PROMPT, MeetingRecap)
        with track_run() as metrics:
            try:
                recap = await chain.ainvoke({"notes": notes})
            except _PARSE_ERRORS as exc:
                raise ProviderError(f"{spec} did not return a valid recap: {exc}") from exc
        log.info("notes.summarized", model=spec, prompt_version=PROMPT_VERSION, ms=metrics.latency_ms,
                 actions=len(recap.action_items))  # fmt: skip
        return SummarizeResponse(model=spec, recap=recap, markdown=recap_to_markdown(recap), metrics=metrics)

    async def draft_email(self, recap: MeetingRecap, model: str | None = None) -> EmailResponse:
        spec = model or self.settings.model
        chain = self._structured(spec, EMAIL_PROMPT, FollowUpEmail)
        with track_run() as metrics:
            email = await chain.ainvoke({"recap": recap.model_dump_json(indent=2)})
        return EmailResponse(model=spec, email=email, metrics=metrics)

    async def compare(self, notes: str, models: list[str]) -> CompareResponse:
        """Run the same notes on several models concurrently. One model failing never fails the batch."""
        notes = self._validate_notes(notes)

        async def one(spec: str) -> CompareResult:
            try:
                res = await self.summarize(notes, spec)
                return CompareResult(model=spec, ok=True, recap=res.recap, metrics=res.metrics)
            except Exception as exc:
                log.warning("notes.compare.failed", model=spec, error=str(exc))
                return CompareResult(model=spec, ok=False, error=str(exc)[:500], metrics=RunMetrics())

        return CompareResponse(results=list(await asyncio.gather(*(one(m) for m in models))))
