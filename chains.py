import json

from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
from langchain_ollama import ChatOllama

from models import MODELS, OLLAMA_BASE_URL
from prompts import FEEDBACK_PROMPT, TEXT_PROMPT
from schemas import AIResponse


def build_chain(model, options, structured=False):
    """Compose the prompt, local model and parser using LCEL."""
    llm = ChatOllama(
        model=MODELS[model]["model_id"],
        base_url=OLLAMA_BASE_URL,
        client_kwargs={"timeout": 120},
        **options,
    )
    if structured:
        constrained = llm.bind(format=AIResponse.model_json_schema())
        return (
            FEEDBACK_PROMPT
            | constrained
            | require_complete_json
            | JsonOutputParser()
            | AIResponse.model_validate
        )
    return TEXT_PROMPT | llm | StrOutputParser()


def require_complete_json(message):
    # JsonOutputParser can recover partial JSON. Reject truncated answers first.
    if message.response_metadata.get("done_reason") == "length":
        raise ValueError("Token limit reached")
    json.loads(message.content)
    return message
