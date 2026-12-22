import pytest

from models import DEFAULT_OPTIONS, validate_options


def test_defaults_are_isolated():
    first = validate_options({"temperature": 0, "seed": 0})
    assert first["seed"] == 0
    assert first["temperature"] == 0
    assert validate_options({}) == DEFAULT_OPTIONS
    assert "seed" not in DEFAULT_OPTIONS


@pytest.mark.parametrize("options", [
    None, [], {"unknown": 1}, {"num_predict": 0}, {"num_ctx": 5000},
    {"top_k": True}, {"top_k": 2.5}, {"temperature": -1}, {"top_p": 1.2},
    {"repeat_penalty": 3}, {"seed": -1}, {"num_predict": 2048, "num_ctx": 2048}
])
def test_invalid_settings(options):
    with pytest.raises(ValueError):
        validate_options(options)
