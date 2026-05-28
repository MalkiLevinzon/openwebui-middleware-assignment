from typing import Any, AsyncIterator

import httpx

from app.config import settings
from app.errors import UpstreamOpenAIError
from app.logging_config import get_logger


logger = get_logger(__name__)


def build_openai_headers() -> dict[str, str]:
    return {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }


def build_openai_chat_url() -> str:
    return f"{settings.openai_base_url.rstrip('/')}/chat/completions"


async def forward_chat_completion(body: dict[str, Any]) -> dict[str, Any]:
    """
    Forward a non-streaming chat completion request to OpenAI.
    """
    if not settings.openai_api_key:
        raise UpstreamOpenAIError(
            message="OpenAI API key is not configured",
            status_code=500,
        )

    request_body = dict(body)
    request_body["stream"] = False

    try:
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
            response = await client.post(
                build_openai_chat_url(),
                headers=build_openai_headers(),
                json=request_body,
            )

            if response.status_code >= 400:
                logger.error(
                    "openai_non_stream_error_status",
                    extra={
                        "event": "openai_non_stream_error_status",
                        "status_code": response.status_code,
                    },
                )
                raise UpstreamOpenAIError(
                    message=f"OpenAI API returned status {response.status_code}",
                    status_code=502,
                )

            logger.info(
                "openai_non_stream_completed",
                extra={"event": "openai_non_stream_completed"},
            )

            return response.json()

    except httpx.TimeoutException as exc:
        raise UpstreamOpenAIError(
            message="OpenAI request timed out",
            status_code=504,
        ) from exc

    except httpx.RequestError as exc:
        raise UpstreamOpenAIError(
            message="OpenAI request failed",
            status_code=502,
        ) from exc


async def stream_chat_completion(body: dict[str, Any]) -> AsyncIterator[bytes]:
    """
    Forward a streaming chat completion request to OpenAI and yield raw SSE chunks.
    """
    if not settings.openai_api_key:
        raise UpstreamOpenAIError(
            message="OpenAI API key is not configured",
            status_code=500,
        )

    request_body = dict(body)
    request_body["stream"] = True

    try:
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                build_openai_chat_url(),
                headers=build_openai_headers(),
                json=request_body,
            ) as response:
                if response.status_code >= 400:
                    logger.error(
                        "openai_stream_error_status",
                        extra={
                            "event": "openai_stream_error_status",
                            "status_code": response.status_code,
                        },
                    )
                    raise UpstreamOpenAIError(
                        message=f"OpenAI API returned status {response.status_code}",
                        status_code=502,
                    )

                async for chunk in response.aiter_bytes():
                    if chunk:
                        yield chunk

                logger.info(
                    "openai_stream_completed",
                    extra={"event": "openai_stream_completed"},
                )

    except httpx.TimeoutException as exc:
        raise UpstreamOpenAIError(
            message="OpenAI streaming request timed out",
            status_code=504,
        ) from exc

    except httpx.RequestError as exc:
        raise UpstreamOpenAIError(
            message="OpenAI streaming request failed",
            status_code=502,
        ) from exc