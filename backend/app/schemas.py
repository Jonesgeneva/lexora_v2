from typing import Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=4000)


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=12)


class PredictRequest(BaseModel):
    facts: str = Field(min_length=10, max_length=6000)
    role: Literal["claimant", "defendant"] = "claimant"
    case_type: str | None = None
