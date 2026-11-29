"""Lightweight, deterministic eval harness: checks facts a correct recap MUST contain.

Each JSONL case: {"id", "notes_file", "expect": {"owners": [...], "decisions_contain": [...],
"actions_contain": [...], "min_actions": n}}. Run in CI against a pinned model to catch prompt regressions.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from meeting_notes.schemas import MeetingRecap
from meeting_notes.service import MeetingNotesService

THRESHOLD = 0.8


def score(recap: MeetingRecap, expect: dict[str, Any]) -> list[tuple[str, bool]]:
    owners = {(a.owner or "").lower() for a in recap.action_items}
    decisions = " ".join(recap.decisions).lower()
    actions = " ".join(a.task for a in recap.action_items).lower()
    checks = [(f"owner:{o}", o.lower() in owners) for o in expect.get("owners", [])]
    checks += [(f"decision:{d}", d.lower() in decisions) for d in expect.get("decisions_contain", [])]
    checks += [(f"action:{a}", a.lower() in actions) for a in expect.get("actions_contain", [])]
    if "min_actions" in expect:
        checks.append((f"min_actions:{expect['min_actions']}", len(recap.action_items) >= expect["min_actions"]))
    return checks


def load_cases(cases_path: Path) -> list[tuple[dict[str, Any], str]]:
    """Read JSONL cases and the notes files they reference (paths relative to the JSONL file)."""
    cases = []
    for line in cases_path.read_text().splitlines():
        if line.strip():
            case = json.loads(line)
            cases.append((case, (cases_path.parent / case["notes_file"]).read_text()))
    return cases


async def run_suite(
    svc: MeetingNotesService, cases: list[tuple[dict[str, Any], str]], model: str | None
) -> dict[str, Any]:
    results, passed, total = [], 0, 0
    for case, notes in cases:
        res = await svc.summarize(notes, model)
        checks = score(res.recap, case["expect"])
        passed += sum(ok for _, ok in checks)
        total += len(checks)
        results.append({"id": case["id"], "failed": [name for name, ok in checks if not ok]})
    return {
        "model": model or svc.settings.model,
        "pass_rate": round(passed / total, 3) if total else 0.0,
        "threshold": THRESHOLD,
        "checks": total,
        "cases": results,
    }
