from typing import Literal
from app.agents.state import AgentState

# Route After Retrieval

def route_after_retrieval(state: AgentState) -> Literal["grade_relevance", "fallback_response"]:

    if state.get("status") == "error":

        return "fallback_response"

    return "grade_relevance"


# Route After Relevance Grading

def route_after_relevance(state: AgentState) -> Literal[ "generate_answer", "rewrite_query", "fallback_response"]:

    print(
        "\n[DEBUG - RELEVANCE]",
        "\nStatus:", state.get("status"),
        "\nRelevant:", state.get("relevant"),
        "\nRetrieval retries:", state.get("retrieval_retries"),
        "\nMax retries:", state.get("max_retries")
    )

    if state.get("status") == "error":
        return "fallback_response"

    if state.get("relevant", False):
        return "generate_answer"

    if state.get("retrieval_retries", 0) < state["max_retries"]:
        return "rewrite_query"

    return "fallback_response"

# Route After Query Rewriting

def route_after_rewrite( state: AgentState) -> Literal[ "retrieve_documents", "fallback_response"]:

    if state.get("status") == "error":

        return "fallback_response"

    return "retrieve_documents"


# Route After Answer Generation

def route_after_generation(state: AgentState) -> Literal["verify_answer", "fallback_response"]:

    if state.get("status") == "error":

        return "fallback_response"

    return "verify_answer"


# Route After Answer Verification

def route_after_verification(state: AgentState) -> Literal["finalize_answer", "retry_generation", "fallback_response"]:

    print(
        "\n[DEBUG - VERIFICATION]",
        "\nStatus:", state.get("status"),
        "\nGrounded:", state.get("grounded"),
        "\nGeneration retries:", state.get("generation_retries"),
        "\nMax retries:", state.get("max_retries")
    )

    if state.get("status") == "error":
        return "fallback_response"

    if state.get("grounded", False):
        return "finalize_answer"

    if state.get("generation_retries", 0) < state["max_retries"]:
        return "retry_generation"

    return "fallback_response"