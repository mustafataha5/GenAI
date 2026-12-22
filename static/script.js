// ========================================
// 1. HTML elements
// ========================================

const form = document.getElementById("prompt-form");

// Model selection
const modelSelect = document.getElementById("model");
const modelInfo = document.getElementById("model-info");
const modelError = document.getElementById("model-error");

// Prompt and streaming
const promptInput = document.getElementById("prompt");
const outputFormat = document.getElementById("output-format");
const formatNote = document.getElementById("format-note");
const streamBox = document.getElementById("stream");

// Buttons
const generateBtn = document.getElementById("generate-btn");
const btnText = generateBtn.querySelector(".btn-text");

const stopBtn = document.getElementById("stop-btn");
const copyBtn = document.getElementById("copy-btn");
const retryBtn = document.getElementById("retry-btn");

// Response elements
const responseBox = document.getElementById("response");
const responseModel = document.getElementById("response-model");
const responseStatus = document.getElementById("response-status");
const statusDot = document.getElementById("status-dot");


// ========================================
// 2. Generation settings elements
// ========================================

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


// ========================================
// 3. Application state
// ========================================

// Models received from Flask
let models = [];

// Controller for cancelling active requests
let controller = null;

// Clipboard feedback timer
let copyTimer = null;


// ========================================
// 4. Load models from backend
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

            const error = await response.json()
                .catch(() => ({}));

            throw new Error(
                error.error || "Could not load models."
            );
        }

        const data = await response.json();

        if (!Array.isArray(data.models)) {
            throw new Error("Invalid model configuration.");
        }

        // Store models received from Flask
        models = data.models;

        // Remove the loading option
        modelSelect.replaceChildren();

        // Create dropdown options dynamically
        for (const model of models) {

            const label = model.available
                ? model.name
                : `${model.name} — Not installed`;

            const option = new Option(
                label,
                model.id
            );

            // Prevent selection of uninstalled models
            option.disabled = !model.available;

            modelSelect.append(option);
        }

        // Select first installed model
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
// 5. Model information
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
// 6. Read generation settings
// ========================================

function getGenerationSettings() {

    const options = {

        temperature: temperatureInput.valueAsNumber,

        num_predict: numPredictInput.valueAsNumber,

        num_ctx: Number(numCtxInput.value),

        top_k: topKInput.valueAsNumber,

        top_p: topPInput.valueAsNumber,

        repeat_penalty: repeatPenaltyInput.valueAsNumber
    };

    // Include the seed only when supplied
    if (seedInput.value !== "") {

        options.seed = seedInput.valueAsNumber;
    }

    return options;
}


// ========================================
// 7. Update slider values
// ========================================

function updateSettingsDisplay() {

    temperatureValue.value =
        temperatureInput.valueAsNumber.toFixed(1);

    topPValue.value =
        topPInput.valueAsNumber.toFixed(2);

    repeatPenaltyValue.value =
        repeatPenaltyInput.valueAsNumber.toFixed(1);
}


// ========================================
// 8. Reset generation settings
// ========================================

function resetGenerationSettings() {

    // Restore default HTML values
    // without resetting the prompt or selected model

    for (const control of settingsControls) {

        if (control.tagName === "SELECT") {

            const defaultOption = Array
                .from(control.options)
                .find(option => option.defaultSelected);

            control.value = (
                defaultOption || control.options[0]
            ).value;

        } else {

            control.value = control.defaultValue;
        }
    }

    updateSettingsDisplay();
}


// ========================================
// 9. Manage loading state
// ========================================

function setLoading(loading) {

    generateBtn.disabled = loading;

    modelSelect.disabled = loading;

    outputFormat.disabled = loading;
    syncFormat();

    resetSettingsBtn.disabled = loading;

    // Disable generation settings during inference
    settingsControls.forEach(control => {

        control.disabled = loading;
    });

    // Show or hide stop button
    stopBtn.hidden = !loading;

    // Show or hide loading spinner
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
// 10. Prepare response area
// ========================================

function prepareResponse(model) {

    responseBox.className = "is-empty";

    responseBox.textContent = "Generating...";

    responseModel.textContent = model.name;

    responseModel.hidden = false;

    statusDot.className = "status-dot is-active";

    responseStatus.textContent =
        "Generating response...";

    copyBtn.disabled = true;

    clearTimeout(copyTimer);

    copyBtn.textContent = "Copy";
}


// ========================================
// 11. Display errors
// ========================================

function showError(message) {

    responseBox.className = "is-error";

    responseBox.textContent = message;

    statusDot.className = "status-dot is-error";

    responseStatus.textContent =
        "Generation failed.";

    copyBtn.disabled = true;
}


// ========================================
// 12. Handle streaming response
// ========================================

async function handleStreaming(response) {

    // Access the incoming response stream
    const reader = response.body.getReader();

    // Decode UTF-8 data
    const decoder = new TextDecoder();

    responseBox.className = "is-streaming";

    responseBox.textContent = "";

    try {

        while (true) {

            const { done, value } = await reader.read();

            // Exit when streaming finishes
            if (done) {
                break;
            }

            // Convert received bytes to text
            const chunk = decoder.decode(value, {
                stream: true
            });

            // Append generated text safely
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
// 13. Handle non-streaming response
// ========================================

async function handleNonStreaming(response) {

    const data = await response.json();

    if (outputFormat.value === "json") {
        responseBox.className = "is-json";
        responseBox.textContent = JSON.stringify(data.response, null, 2);
        return;
    }
    if (typeof data.response !== "string") {

        throw new Error("Invalid AI response.");
    }

    responseBox.className = "";

    responseBox.textContent = data.response;
}


// ========================================
// 14. Generate AI response
// ========================================

async function generateResponse(event) {

    event.preventDefault();

    // Prevent duplicate requests
    if (controller) {
        return;
    }

    // Read form values
    const prompt = promptInput.value.trim();

    const model = getSelectedModel();

    const stream = streamBox.checked && outputFormat.value === "text";

    const options = getGenerationSettings();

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

    // Validate output token limit
    if (options.num_predict >= options.num_ctx) {

        responseModel.hidden = true;

        showError(
            "Maximum output tokens must be smaller " +
            "than the context window."
        );

        numPredictInput.focus();

        return;
    }

    // Create a cancellable request
    controller = new AbortController();

    setLoading(true);

    prepareResponse(model);

    try {

        // Send prompt, model and settings to Flask
        const response = await fetch("/api/generate", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                prompt,
                model: model.id,
                output_format: outputFormat.value,
                stream,
                options
            }),

            signal: controller.signal
        });

        // Handle HTTP errors
        if (!response.ok) {

            const error = await response.json()
                .catch(() => ({}));

            throw new Error(
                error.error || "Generation failed."
            );
        }

        // Select the appropriate response handler
        if (stream) {

            await handleStreaming(response);

        } else {

            await handleNonStreaming(response);
        }

        // Ensure the model returned text
        if (!responseBox.textContent.trim()) {

            throw new Error(
                "The model returned an empty response."
            );
        }

        // Update successful generation state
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

            // Preserve any generated text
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

        // Restore application state
        controller = null;

        setLoading(false);
    }
}


// ========================================
// 15. Stop generation
// ========================================

function stopGeneration() {

    if (controller) {

        controller.abort();
    }
}


// ========================================
// 16. Copy response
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

    // Restore original button label
    copyTimer = setTimeout(() => {

        copyBtn.textContent = "Copy";

    }, 1500);
}


// ========================================
// 17. Keyboard shortcuts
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
// 18. Event listeners
// ========================================

// Submit generation form
form.addEventListener(
    "submit",
    generateResponse
);

// Update model metadata
modelSelect.addEventListener(
    "change",
    updateModelInfo
);

// Keyboard shortcuts
promptInput.addEventListener(
    "keydown",
    handleKeyboardShortcut
);

// Copy generated response
copyBtn.addEventListener(
    "click",
    copyResponse
);

// Stop generation
stopBtn.addEventListener(
    "click",
    stopGeneration
);

// Retry loading models
retryBtn.addEventListener(
    "click",
    loadModels
);

// Reset generation settings
resetSettingsBtn.addEventListener(
    "click",
    resetGenerationSettings
);

// Update slider labels in real time
for (const slider of [
    temperatureInput,
    topPInput,
    repeatPenaltyInput
]) {

    slider.addEventListener(
        "input",
        updateSettingsDisplay
    );
}

// Reveal invalid inputs inside advanced settings
for (const control of settingsControls) {

    control.addEventListener("invalid", () => {

        const panel = control.closest("details");

        if (panel) {
            panel.open = true;
        }
    });
}


// ========================================
// 19. Initialize application
// ========================================

updateSettingsDisplay();

let textStream = streamBox.checked;

function syncFormat() {
    const json = outputFormat.value === "json";
    streamBox.disabled = outputFormat.disabled || json;
    streamBox.checked = !json && textStream;
    formatNote.hidden = !json;
}

streamBox.addEventListener("change", () => { textStream = streamBox.checked; });
outputFormat.addEventListener("change", syncFormat);
syncFormat();
loadModels();
