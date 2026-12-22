"""Compare installed models sequentially using the same feedback."""
from time import perf_counter
from chains import build_chain
from models import validate_options, get_models


def main():
    inputs = {"prompt": "The app is easy to use, but my transfer took three days."}
    options = validate_options({"temperature": 0.1, "seed": 42})
    print(inputs["prompt"])
    for model in get_models():
        print("\n" + model["name"])
        if not model["available"]:
            print("Skipped (not installed)")
            continue
        chain = build_chain(model["id"], options, structured=True)
        start = perf_counter()
        try:
            result = chain.invoke(inputs)
            print(result.model_dump_json(indent=2))
        except Exception as error:
            # Keep the comparison running if one model fails.
            print(f"{type(error).__name__}: {error}")
        print(f"Elapsed time including model loading: {perf_counter() - start:.2f}s")


if __name__ == "__main__":
    main()
