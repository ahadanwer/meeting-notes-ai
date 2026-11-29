from __future__ import annotations

from typer.testing import CliRunner

from meeting_notes import cli
from meeting_notes.service import MeetingNotesService

runner = CliRunner()


def test_summarize_json(monkeypatch, tmp_path, settings, factory, fake_model, recap) -> None:
    fake_model.responses = [recap]
    monkeypatch.setattr(cli, "_service", lambda: MeetingNotesService(settings, factory))
    notes = tmp_path / "notes.txt"
    notes.write_text("Weekly sync. Priya will email the provider today.")
    result = runner.invoke(cli.app, ["summarize", str(notes), "--output", "json"])
    assert result.exit_code == 0, result.output
    assert '"title": "Weekly product sync"' in result.output


def test_errors_exit_2(monkeypatch, tmp_path, settings, factory) -> None:
    monkeypatch.setattr(cli, "_service", lambda: MeetingNotesService(settings, factory))
    notes = tmp_path / "notes.txt"
    notes.write_text("tiny")
    result = runner.invoke(cli.app, ["summarize", str(notes)])
    assert result.exit_code == 2


def test_version() -> None:
    assert runner.invoke(cli.app, ["version"]).exit_code == 0
