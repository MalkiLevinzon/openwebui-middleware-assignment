from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"] | str
    content: Any


class ChatCompletionRequest(BaseModel):
    model: str | None = None
    messages: list[dict[str, Any]]
    stream: bool = False

    # Keep any additional OpenAI-compatible fields, such as:
    # temperature, max_tokens, top_p, tools, tool_choice, etc.
    model_config = {
        "extra": "allow"
    }


class ModelInfo(BaseModel):
    id: str
    object: str = "model"
    created: int = 0
    owned_by: str = "middleware"


class ModelListResponse(BaseModel):
    object: str = "list"
    data: list[ModelInfo]