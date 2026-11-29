# Meeting Notes AI
This is my first Meeting project
[![CI](https://github.com/your-org/meeting-notes-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/meeting-notes-ai/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

> **AI Four Tiers · Tier 1 — LLM.** Prompt → model → answer. No retrieval, no tools: the model uses only what you give it.

Turn messy meeting notes or transcripts into a **validated, structured recap**:
summary, decisions, action items (owner / due / priority), open questions, risks, and a follow-up email.
Works with **local models (Ollama)** and **cloud models (OpenAI GPT, Anthropic Claude, Google Gemini, xAI Grok)**.
Switching between them only changes configuration.

```text
$ meeting-notes summarize examples/product_sync.txt -m anthropic:claude-sonnet-5-5

# Weekly product sync — checkout redesign
...
| Task                                   | Owner | Due      | Priority |
|----------------------------------------|-------|----------|----------|
| Approve new mobile mockups             | Priya | Thursday | high     |
| Email the payment provider about Amex  | Priya | today    | high     |
| Draft canned reply for Amex declines   | Leo   | -        | medium   |
```

## Features
- **Typed output.** LangChain `with_structured_output` + Pydantic schema, with automatic retry when a model returns invalid JSON.
- **Any provider** via a `provider:model` spec. Aliases: `claude`, `gpt`, `gemini`, `grok`, `local`.
- **Compare mode.** The same notes go through N models concurrently; one failure never sinks the batch.
- **Three interfaces** over one service: CLI (Typer), REST API (FastAPI + OpenAPI), Python library.
- **Production basics.** Structured JSON logs with request IDs, token and latency metrics, optional API-key auth, input limits, LangSmith tracing, Docker image, CI.
- **Evals.** A golden set of cases checks that owners and decisions are extracted. CI can gate on the pass rate.

## Quick start

```bash
git clone https://github.com/your-org/meeting-notes-ai && cd meeting-notes-ai
uv sync                                   # or: pip install -e .
cp .env.example .env                      # add keys only for the cloud providers you use

# Local model (free, private)
ollama pull llama3.1:8b
uv run meeting-notes summarize examples/product_sync.txt

# Cloud model + follow-up email
uv run meeting-notes summarize examples/product_sync.txt -m claude:claude-sonnet-5-5 --email

# Side-by-side comparison
uv run meeting-notes compare examples/product_sync.txt \
  -m ollama:llama3.1:8b -m openai:gpt-5-mini -m claude:claude-sonnet-5-5 -m gemini:gemini-2.5-flash -m grok:grok-4
```

### REST API
```bash
uv run meeting-notes serve            # http://localhost:8000/docs
curl -s localhost:8000/v1/summaries -H 'content-type: application/json' \
  -d '{"notes": "Priya will email the provider today. Decided: no Apple Pay this release."}' | jq .recap
```

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/v1/summaries` | Notes → recap + markdown + metrics |
| `POST` | `/v1/emails` | Recap → follow-up email |
| `POST` | `/v1/comparisons` | Same notes on several models |
| `GET` | `/healthz` | Liveness probe |

### Docker (fully offline with Ollama)
```bash
docker compose up -d --build     # API on :8000, Ollama on :11434, pulls llama3.1:8b on first start
```

### As a library
```python
from meeting_notes.config import Settings
from meeting_notes.service import MeetingNotesService

svc = MeetingNotesService.from_settings(Settings(model="openai:gpt-5-mini"))
result = await svc.summarize(open("notes.txt").read())
print(result.recap.action_items)
```

## Configuration
All settings are environment variables (or `.env`). See [`.env.example`](.env.example).

| Variable | Default | Description |
|---|---|---|
| `NOTES_MODEL` | `ollama:llama3.1:8b` | Default model (`provider:model`) |
| `NOTES_MAX_NOTES_CHARS` | `60000` | Reject larger inputs |
| `NOTES_STRUCTURED_OUTPUT_ATTEMPTS` | `2` | Retries on invalid model output |
| `NOTES_TEMPERATURE` | provider default | Sampling temperature |
| `NOTES_LLM_TIMEOUT_S` / `NOTES_LLM_MAX_RETRIES` | `120` / `2` | Provider call policy |
| `NOTES_LOG_FORMAT` | `console` | `json` for production |
| `NOTES_API__API_KEYS` | *(empty)* | JSON list; when set, `X-API-Key` is required |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY`, `XAI_API_KEY` | | Cloud credentials |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local model server (also LM Studio/vLLM-compatible setups) |

**Which model?** Small local models (7–8B) do well here. Cloud models are more reliable on long or messy transcripts.

## Architecture
```
src/meeting_notes/
├── core/            shared with all AI Four Tiers repos: settings base, model factory, logging, errors, API scaffolding
├── config.py        project settings (NOTES_*)
├── schemas.py       domain + API contracts (MeetingRecap is also the model's output schema)
├── prompts.py       versioned prompt templates
├── service.py       business logic (summarize / draft_email / compare)
├── render.py        markdown rendering
├── evals.py         golden-set evaluation
├── api.py           FastAPI adapter
└── cli.py           Typer adapter
```
See [docs/architecture.md](docs/architecture.md) and the [ADRs](docs/adr/).

## Development
```bash
make install     # deps + pre-commit hooks
make check       # ruff + mypy --strict + pytest with coverage (same as CI)
make test-integration                     # real model calls (needs Ollama or keys)
uv run meeting-notes eval -m ollama:llama3.1:8b
```
See [CONTRIBUTING.md](CONTRIBUTING.md). Security reports go through [SECURITY.md](SECURITY.md).

## The AI Four Tiers series
| Tier | Repo | Pattern |
|---|---|---|
| 1 · LLM | **meeting-notes-ai** | prompt → model → structured answer |
| 2 · RAG | policy-qa-rag | + retrieval over your documents |
| 3 · AI Agent | trip-planner-agent | + tools in a loop |
| 4 · Agentic AI | research-team-agentic | + multiple coordinated agents |

## License
[MIT](LICENSE)
