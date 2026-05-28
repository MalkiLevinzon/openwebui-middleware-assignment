import uuid
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from app.config import settings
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
    return {
        "status": "ready" if settings.openai_api_key else "not_ready",
        "openai_api_key_configured": bool(settings.openai_api_key),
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
async def chat_completions(request: Request) -> JSONResponse:
    request_id = str(uuid.uuid4())

    try:
        body = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON body") from exc

    messages = body.get("messages")
    if not isinstance(messages, list):
        raise HTTPException(status_code=400, detail="messages must be a list")

    system_prompt = load_system_prompt()
    updated_messages = inject_system_prompt(messages, system_prompt)

    # זמנית: מחזירים את הבקשה המעודכנת כדי לוודא שההזרקה עובדת.
    # בהמשך נחליף את זה בשליחה אמיתית ל-OpenAI.
    return JSONResponse(
        {
            "request_id": request_id,
            "model": body.get("model", settings.openai_model),
            "messages": updated_messages,
            "stream": body.get("stream", False),
        }
    )