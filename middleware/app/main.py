import uuid
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

from app.config import settings
from app.errors import UpstreamOpenAIError
from app.logging_config import configure_logging, get_logger
from app.openai_proxy import forward_chat_completion, stream_chat_completion
from app.prompt import inject_system_prompt, load_system_prompt


configure_logging()
logger = get_logger(__name__)

app = FastAPI(
    title="Open WebUI Middleware",
    version="1.0.0",
)


@app.get("/health")
async def health() -> dict[str, str]:
    logger.info(
        "health_check",
        extra={"event": "health_check"},
    )
    return {"status": "ok"}


@app.get("/ready")
async def ready() -> dict[str, Any]:
    is_ready = bool(settings.openai_api_key)

    logger.info(
        "readiness_check",
        extra={
            "event": "readiness_check",
            "ready": is_ready,
            "model": settings.openai_model,
        },
    )

    return {
        "status": "ready" if is_ready else "not_ready",
        "openai_api_key_configured": is_ready,
        "model": settings.openai_model,
    }


@app.get("/v1/models")
async def list_models() -> dict[str, Any]:
    logger.info(
        "models_list_requested",
        extra={
            "event": "models_list_requested",
            "model": settings.openai_model,
        },
    )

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

    logger.info(
        "chat_request_received",
        extra={
            "event": "chat_request_received",
            "request_id": request_id,
        },
    )

    try:
        body = await request.json()
    except Exception as exc:
        logger.warning(
            "invalid_json_body",
            extra={
                "event": "invalid_json_body",
                "request_id": request_id,
            },
        )
        raise HTTPException(status_code=400, detail="Invalid JSON body") from exc

    messages = body.get("messages")
    if not isinstance(messages, list):
        logger.warning(
            "invalid_messages",
            extra={
                "event": "invalid_messages",
                "request_id": request_id,
            },
        )
        raise HTTPException(status_code=400, detail="messages must be a list")

    system_prompt = load_system_prompt()
    body["messages"] = inject_system_prompt(messages, system_prompt)

    body["model"] = settings.openai_model
    stream = bool(body.get("stream", False))

    logger.info(
        "system_prompt_injected",
        extra={
            "event": "system_prompt_injected",
            "request_id": request_id,
            "message_count_before": len(messages),
            "message_count_after": len(body["messages"]),
        },
    )

    logger.info(
        "forwarding_to_openai",
        extra={
            "event": "forwarding_to_openai",
            "request_id": request_id,
            "model": settings.openai_model,
            "stream": stream,
        },
    )

    try:
        if stream:
            logger.info(
                "streaming_response_started",
                extra={
                    "event": "streaming_response_started",
                    "request_id": request_id,
                },
            )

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

        logger.info(
            "chat_request_completed",
            extra={
                "event": "chat_request_completed",
                "request_id": request_id,
                "stream": False,
            },
        )

        return JSONResponse(
            content=result,
            headers={"X-Request-ID": request_id},
        )

    except UpstreamOpenAIError as exc:
        logger.error(
            "upstream_openai_error",
            extra={
                "event": "upstream_openai_error",
                "request_id": request_id,
                "status_code": exc.status_code,
                "error_message": exc.message,
            },
        )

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