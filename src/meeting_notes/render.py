from __future__ import annotations

from meeting_notes.schemas import MeetingRecap


def _cell(value: str | None) -> str:
    return (value or "-").replace("|", "\\|")


def recap_to_markdown(recap: MeetingRecap) -> str:
    lines = [f"# {recap.title}", "", recap.summary, ""]
    if recap.attendees:
        lines += [f"**Attendees:** {', '.join(recap.attendees)}", ""]
    if recap.decisions:
        lines += ["## Decisions", *(f"- {d}" for d in recap.decisions), ""]
    if recap.action_items:
        lines += ["## Action items", "", "| Task | Owner | Due | Priority |", "|---|---|---|---|"]
        lines += [
            f"| {_cell(a.task)} | {_cell(a.owner)} | {_cell(a.due)} | {a.priority.value} |" for a in recap.action_items
        ]
        lines.append("")
    for title, items in (("Open questions", recap.open_questions), ("Risks", recap.risks)):
        if items:
            lines += [f"## {title}", *(f"- {x}" for x in items), ""]
    return "\n".join(lines).rstrip() + "\n"
