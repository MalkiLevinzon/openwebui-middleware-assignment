# openwebui-middleware-assignment
openwebui-middleware-assignment
# Open WebUI + FastAPI Middleware

## Overview

This project runs a local stack with three services:

- Open WebUI `0.6.5`
- PostgreSQL for Open WebUI persistence
- FastAPI middleware acting as an OpenAI-compatible proxy

Request flow:

```text
User → Open WebUI → Middleware → OpenAI GPT
```

The middleware injects a mandatory system prompt into every chat completion request.  
The prompt turns GPT into a structured data extractor that returns a consistent JSON response.

## Architecture

```text
Open WebUI
   ↓
FastAPI Middleware
   ↓
OpenAI API

PostgreSQL is used by Open WebUI for persistence.
```

## Project Structure

```text
.
├── README.md
├── SYSTEM_PROMPT.md
├── docker-compose.yml
├── .env.example
├── .gitignore
└── middleware/
    ├── Dockerfile
    ├── requirements.txt
    ├── app/
    │   ├── main.py
    │   ├── config.py
    │   ├── prompt.py
    │   ├── openai_proxy.py
    │   ├── logging_config.py
    │   └── errors.py
    └── tests/
        ├── test_health.py
        ├── test_prompt.py
        ├── test_models.py
        ├── test_errors.py
        └── test_openai_proxy.py
```

## Configuration

Create a `.env` file:

```bash
cp .env.example .env
```

On Windows:

```powershell
copy .env.example .env
```

Set the required values:

```env
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4.1-mini
OPENAI_BASE_URL=https://api.openai.com/v1
REQUEST_TIMEOUT_SECONDS=60
LOG_LEVEL=INFO

POSTGRES_USER=openwebui
POSTGRES_PASSWORD=openwebui
POSTGRES_DB=openwebui
```

Do not commit `.env`.

## Run with Docker Compose

From the project root:

```bash
docker compose up --build
```

Open WebUI:

```text
http://localhost:3000
```

Middleware endpoints:

```text
http://localhost:8000/health
http://localhost:8000/ready
http://localhost:8000/v1/models
```

Stop:

```bash
docker compose down
```

## Local Middleware Development

The middleware can also be run without Docker:

```bash
cd middleware
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Run:

```bash
python -m uvicorn app.main:app --reload --port 8000
```

## API Endpoints

```text
GET  /health
GET  /ready
GET  /v1/models
POST /v1/chat/completions
```

`POST /v1/chat/completions` receives OpenAI-compatible chat requests, prepends the system prompt, forwards the request to OpenAI, and returns the response to Open WebUI.

## Tests

From the `middleware` directory:

```bash
python -m pytest
```

The tests cover:

- health and readiness endpoints
- model listing
- system prompt injection
- invalid request handling
- upstream OpenAI failure handling

## Design Decisions

- **Middleware enforcement:** the system prompt is injected server-side, so every request is handled consistently.
- **PostgreSQL:** used for Open WebUI persistence in a production-like local setup.
- **Docker Compose:** chosen because the assignment requires a local multi-service environment.
- **Configurable model:** the OpenAI model is controlled by `OPENAI_MODEL`; no model is hardcoded.
- **Structured logs:** the middleware logs request lifecycle events with a request ID.
- **Streaming:** streaming responses are proxied back to Open WebUI.

## System Prompt

The prompt is stored in `SYSTEM_PROMPT.md`.

It requires GPT to:

- identify the text type
- extract entities and key data points
- return a fixed JSON structure
- include confidence scores
- avoid inventing missing information
- handle follow-up questions while preserving the same format