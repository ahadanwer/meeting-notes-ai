from __future__ import annotations

import pytest

from meeting_notes.config import Settings
from meeting_notes.schemas import ActionItem, MeetingRecap, Priority
from tests.fakes import FakeChatModel, FakeFactory


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, model="ollama:test-model")


@pytest.fixture
def recap() -> MeetingRecap:
    return MeetingRecap(
        title="Weekly product sync",
        summary="Checkout redesign is behind; beta planned.",
        attendees=["Priya", "Marcus"],
        decisions=["No Apple Pay this release", "Beta to 5% of users"],
        action_items=[
            ActionItem(task="Email the payment provider", owner="Priya", due="today", priority=Priority.HIGH),
            ActionItem(task="Draft Amex macro | support", owner="Leo", due=None, priority=Priority.MEDIUM),
        ],
        open_questions=["Dark mode for checkout?"],
        risks=["Beta could increase declines"],
    )


@pytest.fixture
def fake_model() -> FakeChatModel:
    return FakeChatModel()


@pytest.fixture
def factory(fake_model: FakeChatModel) -> FakeFactory:
    return FakeFactory(default=fake_model)


NOTES = "Weekly sync. Priya will email the provider today. Decided: no Apple Pay this release."
