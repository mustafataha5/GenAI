"""Fake only the network boundary. Flask, LangChain and Pydantic run normally."""
from unittest.mock import patch

import pytest

from app import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setitem(app.config, "TESTING", True)
    return app.test_client()


@pytest.fixture(autouse=True)
def chat():
    with patch("ollama.Client.chat") as fake:
        yield fake


@pytest.fixture(autouse=True)
def tags():
    with patch("models.requests.get") as fake:
        fake.return_value.json.return_value = {"models": [{"name": "llama3.2:3b"}]}
        yield fake


@pytest.fixture
def reply(chat):
    """Feed one or more text fragments to ChatOllama."""
    def arrange(*chunks, reason="stop"):
        chat.return_value = iter([
            {"message": {"role": "assistant", "content": text}, "done": False}
            for text in chunks
        ] + [{"message": {"role": "assistant", "content": ""},
              "done": True, "done_reason": reason}])
    return arrange
