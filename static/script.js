// ========================================
// 1. HTML elements
// ========================================

const form = document.getElementById("prompt-form");

const modelSelect = document.getElementById("model");
const modelInfo = document.getElementById("model-info");
const modelError = document.getElementById("model-error");

const promptInput = document.getElementById("prompt");
const streamBox = document.getElementById("stream");

const generateBtn = document.getElementById("generate-btn");
const btnText = generateBtn.querySelector(".btn-text");

const stopBtn = document.getElementById("stop-btn");
const copyBtn = document.getElementById("copy-btn");
const retryBtn = document.getElementById("retry-btn");

const responseBox = document.getElementById("response");
const responseModel = document.getElementById("response-model");
const responseStatus = document.getElementById("response-status");
const statusDot = document.getElementById("status-dot");


// ========================================
// 2. Application state
// ========================================

// Models received from Flask
let models = [];

// Current request controller
let controller = null;

// Clipboard feedback timer
let copyTimer = null;


// ========================================
// 3. Load models from backend
// ========================================

async function loadModels() {

    modelSelect.disabled = true;
    generateBtn.disabled = true;

    modelInfo.hidden = true;
    modelError.hidden = true;
    retryBtn.hidden = true;

    modelSelect.replaceChildren(
        new Option("Loading models...", "")
    );

    try {

        const response = await fetch("/api/models", {
            cache: "no-store"
        });

        if (!response.ok) {
            throw new Error("Could not load models. Check Ollama.");
        }

        const data = await response.json();

        if (!Array.isArray(data.models)) {
            throw new Error("Invalid model configuration.");
        }

        // Store backend configuration
        models = data.models;

        // Remove loading option
        modelSelect.replaceChildren();

        // Create dropdown options dynamically
        for (const model of models) {

            const label = model.available
                ? model.name
                : `${model.name} — Not installed`;

            const option = new Option(label, model.id);

            option.disabled = !model.available;

            modelSelect.append(option);
        }

        // Find the first installed model
        const firstAvailable = models.find(
            model => model.available
        );

        if (!firstAvailable) {

            modelError.textContent =
                "No supported models are installed.";

            modelError.hidden = false;
            retryBtn.hidden = false;

            return;
        }

        // Select the first available model
        modelSelect.value = firstAvailable.id;

        modelSelect.disabled = false;
        generateBtn.disabled = false;

        updateModelInfo();

    } catch (error) {

        models = [];

        modelSelect.replaceChildren(
            new Option("Models unavailable", "")
        );

        modelError.textContent = error.message;
        modelError.hidden = false;

        retryBtn.hidden = false;
    }
}


// ========================================
// 4. Model information
// ========================================

function getSelectedModel() {

    return models.find(
        model => model.id === modelSelect.value
    );
}


function updateModelInfo() {

    const model = getSelectedModel();

    if (!model) {
        modelInfo.hidden = true;
        return;
    }

    modelInfo.textContent =
        `${model.developer} · ${model.parameters} parameters`;

    modelInfo.hidden = false;
}


// ========================================
// 5. Loading state
// ========================================

function setLoading(loading) {

    generateBtn.disabled = loading;

    modelSelect.disabled = loading;
    streamBox.disabled = loading;

    stopBtn.hidden = !loading;

    generateBtn.classList.toggle(
        "is-loading",
        loading
    );

    btnText.textContent = loading
        ? "Generating..."
        : "Generate";

    responseBox.setAttribute(
        "aria-busy",
        String(loading)
    );
}


// ========================================
// 6. Prepare response area
// ========================================

function prepareResponse(model) {

    responseBox.className = "is-empty";
    responseBox.textContent = "Generating...";

    responseModel.textContent = model.name;
    responseModel.hidden = false;

    statusDot.className = "status-dot is-active";

    responseStatus.textContent = "Generating response...";

    copyBtn.disabled = true;
}


// ========================================
// 7. Display errors
// ========================================

function showError(message) {

    responseBox.className = "is-error";
    responseBox.textContent = message;

    statusDot.className = "status-dot is-error";

    responseStatus.textContent = "Generation failed.";

    copyBtn.disabled = true;
}


// ========================================
// 8. Streaming response
// ========================================

async function handleStreaming(response) {

    const reader = response.body.getReader();

    const decoder = new TextDecoder();

    responseBox.className = "is-streaming";
    responseBox.textContent = "";

    try {

        while (true) {

            const { done, value } = await reader.read();

            if (done) {
                break;
            }

            const chunk = decoder.decode(value, {
                stream: true
            });

            // Append text safely
            responseBox.append(chunk);
        }

        // Flush remaining UTF-8 bytes
        responseBox.append(decoder.decode());

    } finally {

        reader.releaseLock();

        responseBox.classList.remove("is-streaming");
    }
}


// ========================================
// 9. Non-streaming response
// ========================================

async function handleNonStreaming(response) {

    const data = await response.json();

    if (typeof data.response !== "string") {
        throw new Error("Invalid AI response.");
    }

    responseBox.className = "";
    responseBox.textContent = data.response;
}


// ========================================
// 10. Generate AI response
// ========================================

async function generateResponse(event) {

    event.preventDefault();

    // Prevent concurrent submissions
    if (controller) {
        return;
    }

    const prompt = promptInput.value.trim();
    const model = getSelectedModel();
    const stream = streamBox.checked;

    // Validate prompt
    if (!prompt) {
        responseModel.hidden = true;
        showError("Please enter a prompt.");
        return;
    }

    // Validate selected model
    if (!model || !model.available) {
        responseModel.hidden = true;
        showError("Please select an available model.");
        return;
    }

    // Create a cancellable HTTP request
    controller = new AbortController();

    setLoading(true);

    prepareResponse(model);

    try {

        const response = await fetch("/api/generate", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                prompt: prompt,
                model: model.id,
                stream: stream
            }),

            signal: controller.signal
        });

        // Handle backend errors
        if (!response.ok) {

            const error = await response.json()
                .catch(() => ({}));

            throw new Error(
                error.error || "Generation failed."
            );
        }

        // Process response according to selected mode
        if (stream) {

            await handleStreaming(response);

        } else {

            await handleNonStreaming(response);
        }

        if (!responseBox.textContent.trim()) {
            throw new Error("The model returned an empty response.");
        }

        statusDot.className = "status-dot is-success";

        responseStatus.textContent =
            "Generation completed.";

        copyBtn.disabled = false;

    } catch (error) {

        // Handle user cancellation
        if (error.name === "AbortError") {

            statusDot.className = "status-dot";

            responseStatus.textContent =
                "Generation stopped.";

            // Preserve partial generated text
            if (
                responseBox.classList.contains("is-empty") ||
                !responseBox.textContent.trim()
            ) {

                responseBox.className = "is-empty";
                responseBox.textContent =
                    "Generation stopped.";

            } else {

                copyBtn.disabled = false;
            }

        } else {

            showError(error.message);
        }

    } finally {

        controller = null;

        setLoading(false);
    }
}


// ========================================
// 11. Stop generation
// ========================================

function stopGeneration() {

    if (controller) {
        controller.abort();
    }
}


// ========================================
// 12. Copy response
// ========================================

async function copyResponse() {

    const text = responseBox.textContent;

    if (!text.trim() || copyBtn.disabled) {
        return;
    }

    clearTimeout(copyTimer);

    try {

        await navigator.clipboard.writeText(text);

        copyBtn.textContent = "Copied!";

    } catch {

        copyBtn.textContent = "Failed";
    }

    copyTimer = setTimeout(() => {
        copyBtn.textContent = "Copy";
    }, 1500);
}


// ========================================
// 13. Keyboard shortcuts
// ========================================

function handleKeyboardShortcut(event) {

    if (
        (event.ctrlKey || event.metaKey) &&
        event.key === "Enter"
    ) {

        event.preventDefault();

        if (!generateBtn.disabled) {
            form.requestSubmit();
        }
    }
}


// ========================================
// 14. Event listeners
// ========================================

form.addEventListener(
    "submit",
    generateResponse
);

modelSelect.addEventListener(
    "change",
    updateModelInfo
);

promptInput.addEventListener(
    "keydown",
    handleKeyboardShortcut
);

copyBtn.addEventListener(
    "click",
    copyResponse
);

stopBtn.addEventListener(
    "click",
    stopGeneration
);

retryBtn.addEventListener(
    "click",
    loadModels
);

// Generation settings

const temperatureInput =
    document.getElementById("temperature");

const temperatureValue =
    document.getElementById("temperature-value");

const numPredictInput =
    document.getElementById("num-predict");

const numCtxInput =
    document.getElementById("num-ctx");

const topKInput =
    document.getElementById("top-k");

const topPInput =
    document.getElementById("top-p");

const topPValue =
    document.getElementById("top-p-value");

const repeatPenaltyInput =
    document.getElementById("repeat-penalty");

const repeatPenaltyValue =
    document.getElementById("repeat-penalty-value");

const seedInput =
    document.getElementById("seed");

const resetSettingsBtn =
    document.getElementById("reset-settings");

const settingsControls =
    document.querySelectorAll(
        ".settings-panel input, .settings-panel select"
    );

function getGenerationSettings() {

    const options = {

        temperature: temperatureInput.valueAsNumber,

        num_predict: numPredictInput.valueAsNumber,

        num_ctx: Number(numCtxInput.value),

        top_k: topKInput.valueAsNumber,

        top_p: topPInput.valueAsNumber,

        repeat_penalty: repeatPenaltyInput.valueAsNumber
    };

    // Include seed only when supplied
    if (seedInput.value !== "") {
        options.seed = seedInput.valueAsNumber;
    }

    return options;
}    


// ========================================
// 15. Initialize application
// ========================================

loadModels();