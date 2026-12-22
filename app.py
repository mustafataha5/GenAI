import httpx
from ollama import ResponseError
from langchain_core.exceptions import OutputParserException
from chains import build_chain
import requests

from flask import (
    Flask,
    request,
    jsonify,
    render_template,
    Response
)

from models import (
    MODELS,
    DEFAULT_MODEL,
    get_models,
    validate_options
)


app = Flask(__name__)


# ========================================
# 1. Render frontend
# ========================================

@app.get("/")
def home():
    """
    Render the playground interface.
    """

    return render_template("index.html")


# ========================================
# 2. Get supported AI models
# ========================================

@app.get("/api/models")
def list_models():
    """
    Return supported models and installation status.
    """

    try:

        models = get_models()

        return jsonify({
            "models": models
        })

    except requests.exceptions.Timeout:

        return jsonify({
            "error": "Ollama request timed out"
        }), 504

    except requests.exceptions.ConnectionError:

        return jsonify({
            "error": "Cannot connect to Ollama"
        }), 503

    except (
        requests.exceptions.RequestException,
        RuntimeError,
        ValueError
    ):

        return jsonify({
            "error": "Failed to retrieve models"
        }), 502


# ========================================
# 3. Generate AI response
# ========================================

@app.post("/api/generate")
def generate():
    """
    Generate an AI response using the selected model
    and generation settings.
    """

    # Read incoming JSON
    data = request.get_json(silent=True)

    # Validate JSON structure
    if not isinstance(data, dict):

        return jsonify({
            "error": "Invalid JSON body"
        }), 400

    # Extract request parameters
    prompt = data.get("prompt")

    model = data.get("model", DEFAULT_MODEL)

    stream = data.get("stream", True)

    options = data.get("options", {})

    # Validate prompt
    if not isinstance(prompt, str) or not prompt.strip():

        return jsonify({
            "error": "Prompt is required"
        }), 400

    # Validate supported model
    if not isinstance(model, str) or model not in MODELS:

        return jsonify({
            "error": "Unsupported AI model"
        }), 400

    # Validate streaming option
    if not isinstance(stream, bool):

        return jsonify({
            "error": "Stream must be true or false"
        }), 400

    # Validate generation settings
    try:

        options = validate_options(options)

    except ValueError as error:

        return jsonify({
            "error": str(error)
        }), 400

    # Remove surrounding whitespace
    prompt = prompt.strip()

    mode = data.get("output_format", "text")
    if mode not in ("text", "json"):
        return jsonify(error="Choose text or json."), 400

    # Validate the complete object before returning any structured output.
    structured = mode == "json"
    inputs = {"prompt": prompt}
    try:
        chain = build_chain(model, options, structured)
        if structured or not stream:
            result = chain.invoke(inputs)
            if structured:
                result = result.model_dump()
            return jsonify(prompt=prompt, model=model, response=result)

        parts = chain.stream(inputs)
        # Some chat integrations start with an empty metadata chunk.
        first_chunk = next((part for part in parts if part), None)
        if first_chunk is None:
            return jsonify(error="The model returned no text."), 502

    except httpx.TimeoutException:
        return jsonify(error="Generation timed out."), 504
    except (ConnectionError, httpx.ConnectError):
        return jsonify(error="Cannot connect to Ollama."), 503
    except ResponseError as error:
        if error.status_code == 404:
            return jsonify(error="Selected model is not installed."), 503
        return jsonify(error="Ollama generation failed."), 502
    except (ValueError, OutputParserException):
        return jsonify(error="Invalid model output. Try increasing max output tokens."), 502
    except (httpx.HTTPError, RuntimeError):
        return jsonify(error="Generation failed."), 502

    # Forward streaming response
    # ----------------------------------------

    def stream_response():

        try:

            # Send the first generated fragment
            yield first_chunk

            # Forward remaining fragments
            yield from parts

        finally:

            # Close generator and release resources
            parts.close()

    return Response(
        stream_response(),
        mimetype="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "X-AI-Model": model
        }
    )


# ========================================
# 4. Development server
# ========================================

if __name__ == "__main__":
    app.run()
