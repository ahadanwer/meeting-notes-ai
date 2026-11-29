# Contributing

Thanks for helping improve **meeting-notes-ai**!

## Development setup
```bash
# Requires Python 3.11+ and uv (https://docs.astral.sh/uv/)
make install          # uv sync + pre-commit hooks
make check            # lint + type-check + tests (what CI runs)
```

## Workflow
1. Open an issue first for anything bigger than a small fix.
2. Branch from `main`, keep PRs focused, and add or adjust tests.
3. Run `make check` before pushing. CI must be green to merge.
4. Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:` ...).
5. Add a line under **Unreleased** in `CHANGELOG.md` for user-facing changes.

## Project rules
- Business logic lives in `service.py` (and its helpers). `api.py` and `cli.py` are thin adapters.
- `src/meeting_notes/core/` is shared verbatim with the other *AI Four Tiers* projects. Keep it project-agnostic.
- Prompts are versioned in `prompts.py`. Bump `PROMPT_VERSION` when wording changes and re-run evals.
- Unit tests must not call real model providers. Use the fakes in `tests/fakes.py`.
  Tests that need a real provider are marked `@pytest.mark.integration`.
- Never commit secrets. `.env` is git-ignored; document new settings in `.env.example`.
