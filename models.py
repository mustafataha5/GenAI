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
# 3. Default generation settings
# ========================================

DEFAULT_OPTIONS = {
    "temperature": 0.3,
    "num_predict": 300,
    "num_ctx": 4096,
    "top_k": 40,
    "top_p": 0.9,
    "repeat_penalty": 1.1
}


# Allowed generation parameter ranges
OPTION_RULES = {
    "temperature": (0.0, 2.0),
    "num_predict": (1, 4096),
    "top_k": (1, 100),
    "top_p": (0.1, 1.0),
    "repeat_penalty": (1.0, 2.0),
    "seed": (0, 2147483647)
}


# Parameters that require integer values
INTEGER_OPTIONS = {
    "num_predict",
    "top_k",
    "seed"
}


# Supported context window sizes
ALLOWED_CONTEXTS = {
    2048,
    4096,
    8192
}


# ========================================
# 4. Validate generation settings
# ========================================

def validate_options(options: dict) -> dict:
    """
    Validate generation settings received from the frontend.

    Missing parameters are filled using default values.
    """

    if not isinstance(options, dict):
        raise ValueError("Options must be a JSON object")

    # Copy defaults to avoid modifying global configuration
    validated = DEFAULT_OPTIONS.copy()

    for key, value in options.items():

        # Validate context window separately
        if key == "num_ctx":

            if (
                type(value) is not int
                or value not in ALLOWED_CONTEXTS
            ):
                raise ValueError("Invalid context window")

            validated[key] = value

            continue

        # Reject unsupported parameters
        if key not in OPTION_RULES:
            raise ValueError(f"Unsupported option: {key}")

        # Validate numeric values and reject booleans
        if type(value) not in (int, float):
            raise ValueError(f"{key} must be a number")

        # Validate parameters that require integers
        if key in INTEGER_OPTIONS and type(value) is not int:
            raise ValueError(f"{key} must be an integer")

        # Get allowed minimum and maximum
        minimum, maximum = OPTION_RULES[key]

        # Validate parameter range
        if not minimum <= value <= maximum:

            raise ValueError(
                f"{key} must be between {minimum} and {maximum}"
            )

        validated[key] = value

    # Reserve context capacity for the input prompt
    if validated["num_predict"] >= validated["num_ctx"]:

        raise ValueError(
            "Maximum output tokens must be smaller "
            "than the context window"
        )

    return validated


# ========================================
# 5. Get installed Ollama models
# ========================================

def get_installed_models() -> set[str]:
    """
    Retrieve model identifiers installed locally in Ollama.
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

    # Use a set for efficient membership checking
    return {
        model["name"]
        for model in installed
        if isinstance(model, dict)
        and isinstance(model.get("name"), str)
    }


# ========================================
# 6. Get supported model information
# ========================================

def get_models() -> list[dict]:
    """
    Combine supported model configuration with
    installed Ollama models.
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
# 7. Extract generated text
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
# 8. Generate AI response
# ========================================

def generate_response(
    prompt: str,
    model: str = DEFAULT_MODEL,
    stream: bool = True,
    options: dict | None = None
) -> Iterator[str]:
    """
    Generate text using the selected AI model.

    Streaming mode:
        Yield text fragments progressively.

    Non-streaming mode:
        Yield the complete response once.
    """

    # Validate supported model
    if model not in MODELS:
        raise ValueError("Unsupported model")

    # Get selected model configuration
    model_config = MODELS[model]

    # Use default settings when none are supplied
    if options is None:
        options = DEFAULT_OPTIONS.copy()

    # Prepare Ollama request
    payload = {
        "model": model_config["model_id"],
        "prompt": prompt,
        "stream": stream,
        "options": options
    }

    # Send inference request
    with requests.post(
        f"{OLLAMA_BASE_URL}/api/generate",
        json=payload,
        stream=stream,
        timeout=120
    ) as response:

        # Raise an exception for HTTP errors
        response.raise_for_status()

        # Non-streaming generation
        if not stream:

            data = response.json()

            yield extract_text(data)

            return

        # Streaming generation
        for line in response.iter_lines(chunk_size=1):

            # Ignore empty lines
            if not line:
                continue

            # Deserialize the JSON fragment
            data = json.loads(line)

            # Extract generated text
            text = extract_text(data)

            if text:
                yield text

            # Stop when generation finishes
            if data.get("done"):
                return

        raise RuntimeError("Incomplete Ollama response")


# ========================================
# 9. Independent testing
# ========================================

if __name__ == "__main__":

    print("Supported models:\n")

    for model in get_models():
        print(model)

    print("\nAI response:\n")

    for chunk in generate_response(
        prompt="Explain artificial intelligence in three sentences.",
        model="llama",
        stream=True
    ):
        print(chunk, end="", flush=True)

    print()