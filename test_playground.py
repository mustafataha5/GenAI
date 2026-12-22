"""Run with python -m unittest -v. No running Ollama service is required."""
import json
import unittest
from unittest.mock import patch

from app import app
from models import MODELS


class PlaygroundTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        mock = patch("ollama.Client.chat")
        self.chat = mock.start()
        self.addCleanup(mock.stop)

    def generate(self, **options):
        return self.client.post("/api/generate", json={"prompt": "Hello", **options})

    def reply(self, text):
        self.chat.return_value = iter([
            {"message": {"role": "assistant", "content": text}, "done": True, "done_reason": "stop"}
        ])

    def test_page(self):
        self.assertIn(b'output-format', self.client.get("/").data)

    def test_text(self):
        for model in MODELS:
            for stream in (True, False):
                self.reply("مرحبا")
                r = self.generate(model=model, stream=stream, options={"temperature": 0})
                self.assertEqual(r.status_code, 200, r.data)
                self.assertEqual(r.text if stream else r.json["response"], "مرحبا")
                self.assertEqual(self.chat.call_args.kwargs["model"], MODELS[model]["model_id"])

    def test_json(self):
        answer = dict(summary="Slow", sentiment=20, response="Sorry.")
        self.reply(json.dumps(answer))
        r = self.generate(output_format="json")
        self.assertEqual(r.json["response"], answer)
        self.assertIn("properties", self.chat.call_args.kwargs["format"])

    def test_bad_output(self):
        for raw in ['{"summary":"s","response":"a","sentiment":120}',
                    '{"summary":"s","response":"a","sentiment":45']:
            self.reply(raw)
            self.assertEqual(self.generate(output_format="json").status_code, 502)

    def test_invalid_input(self):
        for fields in [dict(output_format="xml"), dict(model="missing"), dict(options={"top_k": False})]:
            self.assertEqual(self.generate(**fields).status_code, 400)
        self.chat.assert_not_called()
