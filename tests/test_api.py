import httpx
import pytest
import requests
from ollama import ResponseError


def test_model_availability(client):
    response = client.get("/api/models")
    assert response.status_code == 200
    assert {m["id"]: m["available"] for m in response.json["models"]} == {
        "llama": True, "granite": False, "mistral": False
    }


@pytest.mark.parametrize("error,status", [
    (requests.Timeout(), 504), (requests.ConnectionError(), 503), (requests.HTTPError(), 502)
])
def test_model_discovery_errors(client, tags, error, status):
    tags.side_effect = error
    assert client.get("/api/models").status_code == status


@pytest.mark.parametrize("body", [
    [], {}, {"prompt": 7}, {"prompt": "   "},
    {"prompt": "a", "model": "unknown"}, {"prompt": "a", "model": []},
    {"prompt": "a", "stream": "false"}, {"prompt": "a", "output_format": "xml"},
    {"prompt": "a", "options": {"num_ctx": 4096, "num_predict": 4096}},
])
def test_reject_bad_input_before_inference(client, chat, body):
    response = client.post("/api/generate", json=body)
    assert response.status_code == 400
    assert response.json["error"]
    chat.assert_not_called()


@pytest.mark.parametrize("error,status", [
    (httpx.ReadTimeout("timeout"), 504), (ConnectionError(), 503),
    (ResponseError("missing", 404), 503), (ResponseError("internal", 500), 502)
])
def test_inference_errors(client, chat, error, status):
    chat.side_effect = error
    response = client.post("/api/generate", json={"prompt": "test"})
    assert response.status_code == status
    assert response.json["error"]
