from datetime import datetime
from typing import Literal
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


# Chat request
class ChatRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=5000
    )

    session_id: str | None = None
    document_id: str | None = None

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str):

        value = value.strip()

        if not value:

            raise ValueError(
                "Question cannot be empty."
            )

        return value


# Source citation
class SourceResponse(BaseModel):

    source_id: int
    document_id: str | None = None
    file_name: str
    page: int | None = None
    chunk_id: str | None = None
    similarity: float


# Agent execution trace
class TraceResponse(BaseModel):

    node: str
    message: str
    status: str
    timestamp: str
    duration_ms: float = 0.0

    details: dict = Field(
        default_factory=dict
    )


# Chat response
class ChatResponse(BaseModel):

    session_id: str
    question: str
    final_query: str
    document_id: str | None = None

    answer: str
    sources: list[SourceResponse]
    execution_trace: list[TraceResponse]

    status: Literal[
        "success",
        "fallback",
        "error"
    ]

    grounded: bool
    relevant: bool
    total_chunks: int

    retrieval_retries: int
    generation_retries: int
    execution_time_ms: float

    error: str | None = None


# Create session
class SessionCreate(BaseModel):

    title: str = Field(
        default="New Chat",
        min_length=1,
        max_length=255
    )


# Session response
class SessionResponse(BaseModel):

    id: str
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


# Stored message response
class MessageResponse(BaseModel):

    id: int
    session_id: str
    document_id: str | None = None

    role: Literal["user", "assistant"]
    content: str

    sources: list[SourceResponse]
    execution_trace: list[TraceResponse]

    status: str
    grounded: bool

    final_query: str | None = None

    retrieval_retries: int
    generation_retries: int
    execution_time_ms: float

    error: str | None = None
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


# Chat history
class ChatHistoryResponse(BaseModel):

    session: SessionResponse
    messages: list[MessageResponse]