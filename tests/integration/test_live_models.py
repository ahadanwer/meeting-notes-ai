"""Opt-in: pytest -m integration. Uses NOTES_MODEL (default: local Ollama)."""

from pathlib import Path

import pytest

from meeting_notes.config import Settings
from meeting_notes.service import MeetingNotesService

pytestmark = pytest.mark.integration
NOTES = (Path(__file__).parents[2] / "examples" / "product_sync.txt").read_text()


async def test_real_model_extracts_owners() -> None:
    res = await MeetingNotesService.from_settings(Settings()).summarize(NOTES)
    owners = {(a.owner or "").lower() for a in res.recap.action_items}
    assert "priya" in owners
    assert res.recap.decisions
