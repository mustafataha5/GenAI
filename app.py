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
    generate_response
)


app = Flask(__name__)


# ========================================
# 1. Render frontend
# ========================================

@app.get("/")
def home():

    return render_template("index.html")


# ========================================
# 2. Get supported models
# ========================================

@app.get("/api/models")
def list_models():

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

    # Parse JSON body
    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "error": "Invalid JSON body"
        }), 400

    # Extract request parameters
    prompt = data.get("prompt")

    model = data.get("model", DEFAULT_MODEL)

    stream = data.get("stream", True)

    # Validate prompt
    if not isinstance(prompt, str) or not prompt.strip():

        return jsonify({
            "error": "Prompt is required"
        }), 400

    # Validate model against supported models
    if not isinstance(model, str) or model not in MODELS:

        return jsonify({
            "error": "Unsupported AI model"
        }), 400

    # Validate streaming mode
    if not isinstance(stream, bool):

        return jsonify({
            "error": "Stream must be true or false"
        }), 400

    prompt = prompt.strip()

    # Create AI response generator
    parts = generate_response(
        prompt=prompt,
        model=model,
        stream=stream
    )

    try:

        # Non-streaming response
        if not stream:

            result = "".join(parts)

            return jsonify({
                "prompt": prompt,
                "model": model,
                "response": result
            })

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

        # Selected model is unavailable in Ollama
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

    # Forward streaming response
    def stream_response():

        try:

            yield first_chunk

            yield from parts

        finally:

            # Close the underlying generator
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