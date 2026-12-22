# GenAI Playground

Run a local language model from a Flask web app. Try a prompt in English or Arabic, switch between streamed and complete answers, or turn customer feedback into validated JSON. The model selector shows which supported models Ollama has installed.

## Quick start

Use Python 3.10+ and a running [Ollama](https://ollama.com/) service. On Ubuntu or WSL, run these commands in the repository root.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
ollama pull llama3.2:3b
python app.py
```

Open [localhost:5000](http://localhost:5000). One model is enough. For a comparison, also run `ollama pull granite3.3:2b` and `ollama pull mistral:7b`, then refresh the page.

## Try the two pipelines

- **Text** supports streaming and complete replies. Try “Explain Kafka in three sentences.”
- **Customer feedback (JSON)** waits for the complete response. Try “The app is easy to use, but my transfer took three days.” The model supplies a summary, a sentiment score from 0 to 100, and a suggested reply. The score is a model estimate. Schema validation checks the structure and range, leaving factual review to the user.

The settings panel controls temperature, output length, context size, top-k, top-p, repetition penalty and an optional seed. If a JSON answer is truncated, increase the output limit while leaving room for the prompt. Stop cancels the browser request. Inference may continue until the server detects the disconnect.

## API

`GET /api/models` lists supported aliases and local availability. `POST /api/generate` accepts a prompt, model alias, output format, streaming preference and generation options.

```bash
curl -sS http://localhost:5000/api/generate \
  -H 'Content-Type: application/json' \
  -d '{"model":"llama","prompt":"Fast app but slow transfers.","output_format":"json","stream":false,"options":{"temperature":0.1}}'
```

Streaming text returns plain text. Other responses are JSON objects with a `response` field containing text or the validated feedback object. JSON mode always buffers the complete answer.

## How the code fits together

- `app.py` handles Flask routes and responses. `models.py` checks installed models and validates generation settings.
- `prompts.py` defines the system and user messages. `chains.py` connects prompt templates, ChatOllama and output parsers through LCEL.
- `schemas.py` defines the Pydantic feedback contract. `compare.py` runs the same feedback through each installed supported model sequentially.

Run `python compare.py` for live inference. Elapsed time includes model loading and varies with hardware and cache state.

## Tests

From the repository root with the virtual environment active, run

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

For optional browser tests, run

```bash
python -m pip install playwright
python -m playwright install chromium
PLAYGROUND_BROWSER=1 python -m pytest -q
```

Tests simulate Ollama responses. To verify live inference, run the comparison and try both output formats in the browser. This project is designed for local learning.

## Author

Mustafa Taha
