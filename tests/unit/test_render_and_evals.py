from meeting_notes.evals import score
from meeting_notes.render import recap_to_markdown


def test_markdown_escapes_pipes_and_has_sections(recap) -> None:
    md = recap_to_markdown(recap)
    assert md.startswith("# Weekly product sync")
    assert "Draft Amex macro \\| support" in md
    for section in ("## Decisions", "## Action items", "## Open questions", "## Risks"):
        assert section in md


def test_eval_scoring(recap) -> None:
    checks = dict(score(recap, {"owners": ["Priya", "Sam"], "decisions_contain": ["apple pay"], "min_actions": 2}))
    assert checks == {"owner:Priya": True, "owner:Sam": False, "decision:apple pay": True, "min_actions:2": True}
