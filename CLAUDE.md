# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Stack overview

Three-service local stack wired up in [docker-compose.yml](docker-compose.yml):

- `open-webui` (chat UI, port 3000) — talks to the middleware as if it were OpenAI (`OPENAI_API_BASE_URL=http://middleware:8000/v1`)
- `middleware` (FastAPI, port 8000) — OpenAI-compatible proxy that injects a mandatory system prompt and forwards to OpenAI
- `postgres` (port 5432) — persistence for Open WebUI only; the middleware is stateless

Request flow: `User → Open WebUI → Middleware (injects system prompt) → OpenAI → Middleware → Open WebUI`.

## Common commands

Run the full stack:

```bash
docker compose up --build
docker compose down
```

Run the middleware locally without Docker (from `middleware/`):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

Tests must be run from the `middleware/` directory because imports use the `app.X` package path:

```bash
cd middleware
python -m pytest
python -m pytest tests/test_prompt.py            # single file
python -m pytest tests/test_prompt.py::test_name # single test
```

## Architecture notes

### System prompt injection ([middleware/app/prompt.py](middleware/app/prompt.py))

The system prompt is **not** baked into code — it is loaded at request time from [SYSTEM_PROMPT.md](SYSTEM_PROMPT.md) and only the section between the `## Prompt` and `## Prompt Design Explanation` markdown headers is used (see `extract_prompt_section`). The rest of the file is human-facing rationale and must not leak into the model. `load_system_prompt()` searches multiple parent directories so it works both inside the container (where the file is copied to `/app/SYSTEM_PROMPT.md` via the Dockerfile) and during local dev.

`inject_system_prompt()` always prepends the mandatory system message — even when the client already supplied one. This is by design: Open WebUI users cannot override the extractor behavior.

### OpenAI proxy ([middleware/app/openai_proxy.py](middleware/app/openai_proxy.py))

Two code paths based on the request's `stream` field:

- Non-streaming: `forward_chat_completion()` uses `httpx.AsyncClient` with `settings.request_timeout_seconds`, awaits the full JSON response.
- Streaming: `stream_chat_completion()` uses `timeout=None` and `aiter_bytes()` to pass SSE chunks through verbatim. [main.py](middleware/app/main.py) wraps this in a `StreamingResponse` with `media_type="text/event-stream"`.

All upstream failures (≥400 status, timeout, network error) are normalized into `UpstreamOpenAIError` ([middleware/app/errors.py](middleware/app/errors.py)) with an appropriate proxy status code (502/504), then converted to a JSON error response in [main.py:172-191](middleware/app/main.py#L172-L191).

### Model handling

The model is **always overridden** to `settings.openai_model` in [main.py:113](middleware/app/main.py#L113) — whatever model the client sends is ignored. `/v1/models` reports only the single configured model. To change the model, set `OPENAI_MODEL` in `.env`; no code change is needed.

### Configuration ([middleware/app/config.py](middleware/app/config.py))

Uses `pydantic-settings` to read from `.env` (or env vars in Docker). Settings are loaded once at import time into the module-level `settings` singleton. Tests that need different values use `monkeypatch.setattr(settings, ...)` rather than reloading the module.

### Logging ([middleware/app/logging_config.py](middleware/app/logging_config.py))

Structured JSON logs via `python-json-logger`. Every chat request gets a `request_id` (uuid4) that is echoed in the `X-Request-ID` response header and in every log line via the `extra={"event": ..., "request_id": ...}` pattern. When adding new log statements, follow this convention so requests stay traceable.

## Testing conventions

- `pytest-asyncio` is used for async endpoints; mark coroutine tests with `@pytest.mark.asyncio`.
- HTTP calls to OpenAI are mocked with `respx` (see [test_openai_proxy.py](middleware/tests/test_openai_proxy.py)). Do not make real network calls in tests.
- `settings` is mutated via `monkeypatch.setattr(settings, "openai_api_key", ...)` rather than env vars, because the singleton is already constructed.
