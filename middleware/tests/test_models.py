from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_models_endpoint_returns_openai_compatible_shape():
    response = client.get("/v1/models")

    assert response.status_code == 200

    data = response.json()

    assert data["object"] == "list"
    assert isinstance(data["data"], list)
    assert len(data["data"]) == 1

    model = data["data"][0]

    assert "id" in model
    assert model["object"] == "model"
    assert model["owned_by"] == "middleware"