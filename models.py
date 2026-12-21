import json

from collections.abc import Iterator

import requests


# ========================================
# 1. Ollama configuration
# ========================================

OLLAMA_BASE_URL = "http://localhost:11434"

DEFAULT_MODEL = "llama"


# ========================================
# 2. Supported AI models
# ========================================

MODELS = {

    "llama": {
        "name": "Llama 3.2",
        "model_id": "llama3.2:3b",
        "developer": "Meta",
        "parameters": "3.2B"
    },

    "granite": {
        "name": "Granite 3.3",
        "model_id": "granite3.3:2b",
        "developer": "IBM",
        "parameters": "2B"
    },

    "mistral": {
        "name": "Mistral 7B",
        "model_id": "mistral:7b",
        "developer": "Mistral AI",
        "parameters": "7B"
    }

}


# ========================================
# 3. Get installed Ollama models
# ========================================

def get_installed_models() -> set[str]:
    """
    Return the model identifiers installed in Ollama.
    """

    response = requests.get(
        f"{OLLAMA_BASE_URL}/api/tags",
        timeout=5
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        raise RuntimeError("Invalid Ollama response")

    installed = data.get("models")

    if not isinstance(installed, list):
        raise RuntimeError("Invalid model list")

    return {
        model["name"]
        for model in installed
        if isinstance(model, dict)
        and isinstance(model.get("name"), str)
    }


# ========================================
# 4. Get supported model information
# ========================================

def get_models() -> list[dict]:
    """
    Combine our supported model configuration
    with installed Ollama models.
    """

    installed_models = get_installed_models()

    result = []

    for model_id, config in MODELS.items():

        result.append({
            "id": model_id,
            "name": config["name"],
            "developer": config["developer"],
            "parameters": config["parameters"],
            "available": config["model_id"] in installed_models
        })

    return result


# ========================================
# 5. Extract generated text
# ========================================

def extract_text(data: dict) -> str:
    """
    Validate Ollama output and extract generated text.
    """

    if not isinstance(data, dict):
        raise RuntimeError("Invalid Ollama response")

    if "error" in data:
        raise RuntimeError("Ollama generation failed")

    if not isinstance(data.get("response"), str):
        raise RuntimeError("Missing response text")

    return data["response"]


# ========================================
# 6. Generate AI response
# ========================================

def generate_response(
    prompt: str,
    model: str = DEFAULT_MODEL,
    stream: bool = True
) -> Iterator[str]:
    """
    Generate text using the selected AI model.

    Streaming:
        Yield text fragments progressively.

    Non-streaming:
        Yield the complete response once.
    """

    # Validate supported model
    if model not in MODELS:
        raise ValueError("Unsupported model")

    # Get selected model configuration
    model_config = MODELS[model]

    # Prepare Ollama request
    payload = {
        "model": model_config["model_id"],
        "prompt": prompt,
        "stream": stream,
        "options": {
            "temperature": 0.3,
            "num_predict": 300,
            "num_ctx": 4096
        }
    }

    # Send inference request
    with requests.post(
        f"{OLLAMA_BASE_URL}/api/generate",
        json=payload,
        stream=stream,
        timeout=120
    ) as response:

        response.raise_for_status()

        # Non-streaming generation
        if not stream:

            data = response.json()

            yield extract_text(data)

            return

        # Streaming generation
        for line in response.iter_lines(chunk_size=1):

            if not line:
                continue

            data = json.loads(line)

            text = extract_text(data)

            if text:
                yield text

            if data.get("done"):
                return

        raise RuntimeError("Incomplete Ollama response")


# ========================================
# 7. Independent testing
# ========================================

if __name__ == "__main__":

    print("Supported models:")

    for model in get_models():
        print(model)

    print("\nAI response:\n")

    for chunk in generate_response(
        prompt="Explain artificial intelligence.",
        model="llama",
        stream=True
    ):
        print(chunk, end="", flush=True)

    print()