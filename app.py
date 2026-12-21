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
    generate_response,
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

    # Create the response generator
    parts = generate_response(
        prompt=prompt,
        model=model,
        stream=stream,
        options=options
    )

    try:

        # ----------------------------------------
        # Non-streaming response
        # ----------------------------------------

        if not stream:

            result = "".join(parts)

            return jsonify({
                "prompt": prompt,
                "model": model,
                "response": result
            })

        # ----------------------------------------
        # Streaming response
        # ----------------------------------------

        # Read first fragment before sending HTTP headers
        first_chunk = next(parts, None)

        if first_chunk is None:

            return jsonify({
                "error": "The model returned no text"
            }), 502

    except requests.exceptions.Timeout:

        return jsonify({
            "error": "AI generation timed out"
        }), 504

    except requests.exceptions.ConnectionError:

        return jsonify({
            "error": "Cannot connect to Ollama"
        }), 503

    except requests.exceptions.HTTPError as error:

        # Handle missing models
        if (
            error.response is not None
            and error.response.status_code == 404
        ):

            return jsonify({
                "error": "Selected model is not installed"
            }), 503

        return jsonify({
            "error": "Ollama returned an error"
        }), 502

    except (
        requests.exceptions.RequestException,
        RuntimeError,
        ValueError
    ):

        return jsonify({
            "error": "AI generation failed"
        }), 502

    # ----------------------------------------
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
    app.run(debug=True)