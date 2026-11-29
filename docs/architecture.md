# Architecture

## Context
```mermaid
flowchart LR
    U[User / client app] -->|CLI| CLI[cli.py]
    U -->|HTTP JSON| API[api.py FastAPI]
    CLI --> SVC[MeetingNotesService]
    API --> SVC
    SVC --> PR[prompts.py<br/>versioned templates]
    SVC --> MF[core.ModelFactory]
    MF -->|init_chat_model| P1[(Ollama - local)]
    MF --> P2[(OpenAI)]
    MF --> P3[(Anthropic)]
    MF --> P4[(Google Gemini)]
    MF --> P5[(xAI Grok)]
    SVC --> OBS[core.observability<br/>tokens + latency]
```

## Layers
| Layer | Responsibility | May depend on |
|---|---|---|
| `api.py`, `cli.py` | Transport only: parse input, call the service, format output | service, schemas |
| `service.py` | Use cases, validation, retries, orchestration | core, prompts, schemas |
| `prompts.py`, `schemas.py` | Prompt templates and data contracts | core |
| `core/` | Cross-cutting: settings, model factory, logging, errors, metrics | third-party libs only |

Dependencies point inward. The service never imports FastAPI or Typer, so it can also run in
a queue worker, a notebook, or a serverless function.

## Request flow (`POST /v1/summaries`)
1. The middleware assigns or propagates `X-Request-ID` and binds it to the structured log context.
2. The API-key dependency checks `X-API-Key` when keys are configured.
3. The service validates the input size and resolves the model spec (request override → `NOTES_MODEL`).
4. `SUMMARY_PROMPT | model.with_structured_output(MeetingRecap)` runs, retried on parse or validation errors.
5. A `track_run()` callback collects tokens per model and latency. The response includes the recap, markdown and metrics.
6. Domain errors map to JSON `{code, message, request_id}` with the right HTTP status.

## Quality attributes
- **Portability.** One `provider:model` string selects any of five providers. There are no vendor SDK calls outside `core/llm.py`.
- **Reliability.** Provider SDK retries for transport errors, LCEL `.with_retry` for invalid structured output, and per-model isolation in compare mode.
- **Scalability.** Stateless async service: run N replicas behind a load balancer. Model clients are pooled per process.
- **Observability.** JSON logs, request IDs, token and latency metrics, and opt-in LangSmith tracing (`LANGSMITH_TRACING=true`).
- **Security.** Secrets held as `SecretStr` and never logged, optional API keys, input size limits, non-root container.
