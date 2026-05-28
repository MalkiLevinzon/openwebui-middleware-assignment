import uuid
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

from app.config import settings
from app.errors import UpstreamOpenAIError
from app.openai_proxy import forward_chat_completion, stream_chat_completion
from app.prompt import inject_system_prompt, load_system_prompt


app = FastAPI(
    title="Open WebUI Middleware",
    version="1.0.0",
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
async def ready() -> dict[str, Any]:
    is_ready = bool(settings.openai_api_key)

    return {
        "status": "ready" if is_ready else "not_ready",
        "openai_api_key_configured": is_ready,
        "model": settings.openai_model,
    }


@app.get("/v1/models")
async def list_models() -> dict[str, Any]:
    return {
        "object": "list",
        "data": [
            {
                "id": settings.openai_model,
                "object": "model",
                "created": 0,
                "owned_by": "middleware",
            }
        ],
    }


@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    request_id = str(uuid.uuid4())

    try:
        body = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON body") from exc

    messages = body.get("messages")
    if not isinstance(messages, list):
        raise HTTPException(status_code=400, detail="messages must be a list")

    system_prompt = load_system_prompt()
    body["messages"] = inject_system_prompt(messages, system_prompt)

    # To keep behavior predictable, use the configured OpenAI model.
    # Open WebUI may send a model name exposed by /v1/models.
    body["model"] = settings.openai_model

    stream = bool(body.get("stream", False))

    try:
        if stream:
            return StreamingResponse(
                stream_chat_completion(body),
                media_type="text/event-stream",
                headers={
                    "X-Request-ID": request_id,
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                },
            )

        result = await forward_chat_completion(body)
        return JSONResponse(
            content=result,
            headers={"X-Request-ID": request_id},
        )

    except UpstreamOpenAIError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "message": exc.message,
                    "type": "upstream_error",
                    "request_id": request_id,
                }
            },
        )