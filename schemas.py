from pydantic import BaseModel, ConfigDict, Field


class AIResponse(BaseModel):
    """The contract between the feedback model and our application."""
    model_config = ConfigDict(strict=True, extra="forbid", str_strip_whitespace=True)

    summary: str = Field(min_length=1)
    sentiment: int = Field(ge=0, le=100)
    response: str = Field(min_length=1)
