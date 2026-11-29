# ADR 0001 — LangChain as the provider abstraction

- **Status:** Accepted · 2026-11-26

## Context
We must support Ollama (local), OpenAI, Anthropic, Google Gemini and xAI Grok, and switch between them
with configuration. Each vendor SDK differs in message format, tool calling, structured output and errors.

## Decision
Use LangChain's standard chat-model interface (`init_chat_model`) and the official `langchain-<provider>`
integration packages. Models are addressed as `provider:model` strings. `core/llm.py` is the only place
that creates models; it injects credentials, timeouts, retries and token limits uniformly.

## Consequences
- ✅ One code path for structured output, tool calling, streaming and usage metadata across vendors.
- ✅ Ecosystem: LangSmith tracing, LangGraph agents, and maintained integrations.
- ⚠️ Dependency on LangChain release cadence. Mitigated by version bounds and Dependabot grouping.
- Alternatives considered: LiteLLM (a good router, but weaker structured-output and agent story); raw SDKs
  (maximum control, but we would re-implement adapters, retries and tool-calling translation).
