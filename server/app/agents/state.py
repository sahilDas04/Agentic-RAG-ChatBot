from typing import TypedDict, Annotated, Literal
from operator import add


class AgentState(TypedDict, total=False):

    # User input
    question: str
    query: str
    document_id: str | None

    # Retrieval information
    chunks: list[dict]
    context: str
    sources: list[dict]
    total_chunks: int
    has_context: bool

    # Relevance grading
    relevant: bool
    relevance_reason: str

    # Answer generation
    answer: str

    # Hallucination verification
    grounded: bool
    hallucination_reason: str

    # Retry management
    retrieval_retries: int
    generation_retries: int
    max_retries: int

    # Execution tracking
    execution_trace: Annotated[list[dict], add]

    # Workflow status
    status: Literal[
        "running",
        "success",
        "fallback",
        "error"
    ]

    error: str | None
    execution_time_ms: float