# ADR 0002 — Pydantic schemas as the model output contract

- **Status:** Accepted · 2026-11-26

## Decision
The model must return a `MeetingRecap` through `with_structured_output`. Native JSON-schema or tool modes
are chosen per provider by LangChain. Invalid outputs are retried (`NOTES_STRUCTURED_OUTPUT_ATTEMPTS`)
and then surfaced as `ProviderError` (HTTP 502). We never fall back to free-text parsing.

## Consequences
- Downstream systems (Jira, Slack, email) get typed data or a clear error, never half-parsed text.
- Field descriptions are part of the prompt. Changing them is a prompt change, so bump `PROMPT_VERSION` and re-run evals.
