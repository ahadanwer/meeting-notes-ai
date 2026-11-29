from __future__ import annotations

import pytest

from meeting_notes.config import Settings
from meeting_notes.core import InvalidInputError, ProviderError
from meeting_notes.schemas import FollowUpEmail, MeetingRecap
from meeting_notes.service import MeetingNotesService
from tests.conftest import NOTES
from tests.fakes import FakeChatModel, FakeFactory


def make(settings: Settings, factory: FakeFactory) -> MeetingNotesService:
    return MeetingNotesService(settings, factory)  # type: ignore[arg-type]


async def test_summarize_returns_recap_and_markdown(settings, factory, fake_model, recap) -> None:
    fake_model.responses = [recap]
    res = await make(settings, factory).summarize(NOTES)
    assert res.recap == recap
    assert res.model == "ollama:test-model"
    assert "| Email the payment provider | Priya | today | high |" in res.markdown
    assert factory.requested == ["ollama:test-model"]


async def test_model_override(settings, factory, fake_model, recap) -> None:
    fake_model.responses = [recap]
    res = await make(settings, factory).summarize(NOTES, model="anthropic:claude-sonnet-5-5")
    assert res.model == "anthropic:claude-sonnet-5-5"


async def test_retries_invalid_structured_output(settings, factory, fake_model, recap) -> None:
    fake_model.responses = [{"title": "missing fields"}, recap]  # first reply fails validation
    res = await make(settings, factory).summarize(NOTES)
    assert res.recap.title == recap.title


async def test_gives_up_after_configured_attempts(settings, factory, fake_model) -> None:
    fake_model.responses = [{"bad": 1}, {"bad": 2}]
    with pytest.raises(ProviderError, match="valid recap"):
        await make(settings, factory).summarize(NOTES)


@pytest.mark.parametrize("notes", ["too short", "x" * 70_000])
async def test_input_limits(settings, factory, notes) -> None:
    with pytest.raises(InvalidInputError):
        await make(settings, factory).summarize(notes)


async def test_draft_email(settings, factory, fake_model, recap) -> None:
    fake_model.responses = [FollowUpEmail(subject="Recap", body="Thanks all")]
    res = await make(settings, factory).draft_email(recap)
    assert res.email.subject == "Recap"


async def test_compare_isolates_failures(settings, recap) -> None:
    good = FakeChatModel(responses=[recap])
    bad = FakeChatModel(responses=[RuntimeError("provider down")])
    factory = FakeFactory({"ollama:a": good, "openai:b": bad})
    res = await make(settings, factory).compare(NOTES, ["ollama:a", "openai:b"])
    by_model = {r.model: r for r in res.results}
    assert by_model["ollama:a"].ok
    assert isinstance(by_model["ollama:a"].recap, MeetingRecap)
    assert not by_model["openai:b"].ok
    assert "provider down" in (by_model["openai:b"].error or "")
