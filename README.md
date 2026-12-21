# GenAI Playground

A hands-on Generative AI learning project built with Flask,
Ollama and vanilla JavaScript.

The project explores local LLM inference, model integration,
streaming responses and generation parameters.

## Technology Stack

- Python
- Flask
- Ollama
- Requests
- HTML5
- CSS3
- JavaScript

## Features

- Local LLM inference
- Streaming and non-streaming responses
- Dynamic model selection
- Installed model detection
- Configurable generation parameters
- Response copying
- Generation cancellation
- Responsive interface
- Backend input validation

## Supported Models

| Model | Ollama Identifier |
|---|---|
| Meta Llama 3.2 | llama3.2:3b |
| IBM Granite 3.3 | granite3.3:2b |
| Mistral 7B | mistral:7b |

## Project Structure

```text
genai-playground/
├── app.py
├── models.py
├── requirements.txt
├── README.md
├── .gitignore
├── templates/
│   └── index.html
└── static/
    ├── script.js
    └── style.css
```

## Installation

### Clone the repository

```bash
git clone https://github.com/mustafataha5/GenAI.git
cd GenAI
```

### Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Download Ollama models

Install Ollama first and ensure its service is running.

```bash
ollama pull llama3.2:3b
ollama pull granite3.3:2b
ollama pull mistral:7b
```

Only one supported model is required to begin.

### Run the application

```bash
python app.py
```

Open http://localhost:5000

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Playground interface |
| GET | /api/models | Supported models and availability |
| POST | /api/generate | Generate AI responses |

## Roadmap

- [x] Flask application setup
- [x] Local Ollama integration
- [x] Llama inference
- [x] Streaming implementation
- [ ] Verify multiple model integration
- [ ] Verify generation parameter controls
- [ ] LangChain integration
- [ ] Prompt templates
- [ ] LangChain Expression Language (LCEL)
- [ ] Structured JSON output
- [ ] Token usage and performance metrics
- [ ] Model comparison
- [ ] Automated testing

## Project Status

In development for educational purposes.

## Author

Mustafa Taha