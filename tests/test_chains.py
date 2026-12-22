import json

import pytest

from models import MODELS


@pytest.mark.parametrize("model", list(MODELS))
@pytest.mark.parametrize("stream", [True, False])
def test_text_modes(client, model, stream, chat, reply):
    reply("مرحبا", " بالعالم")
    response = client.post("/api/generate", json={
        "model": model, "prompt": "Hello", "stream": stream,
        "options": {"seed": 0, "temperature": 0.2, "num_predict": 120}
    })
    assert response.status_code == 200
    if stream:
        assert response.mimetype == "text/plain"
        assert response.headers["X-AI-Model"] == model
        assert [part.decode() for part in response.response if part] == ["مرحبا", " بالعالم"]
    else:
        assert response.json["response"] == "مرحبا بالعالم"
    sent = chat.call_args.kwargs
    assert sent["model"] == MODELS[model]["model_id"]
    assert sent["options"]["num_predict"] == 120
    assert sent["options"]["seed"] == 0


@pytest.mark.parametrize("stream", [True, False])
def test_json_is_always_validated_before_delivery(client, chat, reply, stream):
    answer = {"summary": "Slow transfer", "sentiment": 15, "response": "Sorry."}
    reply(json.dumps(answer))
    response = client.post("/api/generate", json={
        "prompt": "Slow transfer", "output_format": "json", "stream": stream
    })
    assert response.status_code == 200
    assert response.json["response"] == answer
    assert set(chat.call_args.kwargs["format"]["required"]) == set(answer)


@pytest.mark.parametrize("raw", [
    "not JSON", '{"summary":"a","sentiment":50,"response":"b"',
    '{"summary":"a","sentiment":101,"response":"b"}',
    '{"summary":"a","sentiment":"10","response":"b"}',
    '{"summary":"a","sentiment":10}', '[]',
    '{"summary":" ","sentiment":10,"response":"b"}',
    '{"summary":"a","sentiment":10,"response":"b","extra":1}',
])
def test_malformed_or_invalid_json(client, reply, raw):
    reply(raw)
    response = client.post("/api/generate", json={"prompt":"test", "output_format":"json"})
    assert response.status_code == 502
    assert "error" in response.json


def test_truncated_generation(client, reply):
    reply('{"summary":"a","sentiment":10,"response":"b"}', reason="length")
    response = client.post("/api/generate", json={"prompt":"test", "output_format":"json"})
    assert response.status_code == 502
