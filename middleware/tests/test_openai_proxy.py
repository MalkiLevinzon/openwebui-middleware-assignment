import pytest
import respx
from httpx import Response

from app.config import settings
from app.errors import UpstreamOpenAIError
from app.openai_proxy import forward_chat_completion


@pytest.mark.asyncio
@respx.mock
async def test_forward_chat_completion_raises_on_openai_500(monkeypatch):
    monkeypatch.setattr(settings, "openai_api_key", "test-key")
    monkeypatch.setattr(settings, "openai_base_url", "https://api.openai.com/v1")

    respx.post("https://api.openai.com/v1/chat/completions").mock(
        return_value=Response(500, json={"error": {"message": "server error"}})
    )

    with pytest.raises(UpstreamOpenAIError) as exc_info:
        await forward_chat_completion(
            {
                "model": "gpt-4.1-mini",
                "messages": [
                    {"role": "user", "content": "hello"}
                ],
                "stream": False,
            }
        )

    assert exc_info.value.status_code == 502
    assert "OpenAI API returned status 500" in exc_info.value.message