"""Domain + API schemas. ``MeetingRecap`` doubles as the structured-output contract given to the model,
so field descriptions are part of the prompt - keep them precise."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field

from meeting_notes.core import RunMetrics


class Priority(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ActionItem(BaseModel):
    task: str = Field(description="What must be done, starting with a verb")
    owner: str | None = Field(description="Person responsible, exactly as named in the notes; null if not stated")
    due: str | None = Field(description="Due date as written in the notes; null if not stated")
    priority: Priority = Field(description="high if blocking, customer-facing or due within a week")


class MeetingRecap(BaseModel):
    """All fields are required on purpose: optional fields let models silently return empty lists."""

    title: str = Field(description="Short meeting title")
    summary: str = Field(description="3-5 sentence summary of what was discussed")
    attendees: list[str] = Field(description="Names of attendees; empty list if not listed")
    decisions: list[str] = Field(description="Every decision explicitly agreed in the meeting")
    action_items: list[ActionItem] = Field(description="Every task someone agreed or was asked to do")
    open_questions: list[str] = Field(description="Unresolved questions or parked topics")
    risks: list[str] = Field(description="Risks or blockers mentioned")


class FollowUpEmail(BaseModel):
    subject: str
    body: str = Field(description="Plain-text email body, under 180 words")


# ---------------------------------------------------------------------------------- API contracts
class SummarizeRequest(BaseModel):
    notes: str = Field(min_length=20, description="Raw meeting notes or transcript")
    model: str | None = Field(None, description="Override model, e.g. 'openai:gpt-5-mini'", examples=[None])


class SummarizeResponse(BaseModel):
    model: str
    recap: MeetingRecap
    markdown: str
    metrics: RunMetrics


class EmailRequest(BaseModel):
    recap: MeetingRecap
    model: str | None = None


class EmailResponse(BaseModel):
    model: str
    email: FollowUpEmail
    metrics: RunMetrics


class CompareRequest(BaseModel):
    notes: str = Field(min_length=20)
    models: list[str] = Field(
        min_length=1, max_length=8, examples=[["ollama:llama3.1:8b", "anthropic:claude-sonnet-5-5"]]
    )


class CompareResult(BaseModel):
    model: str
    ok: bool
    recap: MeetingRecap | None = None
    error: str | None = None
    metrics: RunMetrics


class CompareResponse(BaseModel):
    results: list[CompareResult]
