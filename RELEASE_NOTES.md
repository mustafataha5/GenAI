# GenAI Playground v1.0.0 — Release candidate

This local learning app combines Flask, LangChain and Ollama. Select Llama 3.2, Granite 3.3 or Mistral 7B, control generation settings, and compare answers on the same input.

- Stream text or request a complete answer.
- Analyze customer feedback with a schema-constrained JSON pipeline and Pydantic validation.
- Compare installed models sequentially, including elapsed time.
- Run pytest checks for API errors, generation settings, model selection, structured output and the browser interface.

## Verification before tagging

Run the tests described in the README. Check live text and JSON output on each installed model using the playground and compare.py. Record which models ran successfully. The automated tests use simulated Ollama responses.
