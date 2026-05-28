from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_chat_completion_returns_400_when_messages_missing():
    response = client.post(
        "/v1/chat/completions",
        json={
            "model": "gpt-4.1-mini",
            "stream": False,
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "messages must be a list"


def test_chat_completion_returns_400_when_messages_is_not_list():
    response = client.post(
        "/v1/chat/completions",
        json={
            "model": "gpt-4.1-mini",
            "messages": "not-a-list",
            "stream": False,
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "messages must be a list"