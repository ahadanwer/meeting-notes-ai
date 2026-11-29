# Security policy

## Reporting a vulnerability
Please **do not open a public issue**. Use GitHub's
[private vulnerability reporting](https://github.com/your-org/meeting-notes-ai/security/advisories/new).
We aim to acknowledge reports within 3 working days.

## Supported versions
The latest minor release receives security fixes.

## Operational guidance
- API keys are read from the environment, held as `SecretStr` and never logged.
- Set `NOTES_API__API_KEYS='["..."]'` to require an `X-API-Key` header on the HTTP API.
- Model output is untrusted input. Do not render it as HTML without escaping.
- Data sent to a cloud provider is subject to that provider's terms. Use the Ollama provider
  for data that must stay on your infrastructure.
