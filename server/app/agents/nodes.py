import re
from datetime import datetime, timezone
from time import perf_counter
from app.agents.state import AgentState
from app.services.retriever import get_retriever_service
from app.services.llm import get_llm_service


# Execution Trace Helper

def create_trace(node: str, message: str, start_time: float, status: str = "success", details: dict | None = None) -> dict:

    return {
        "node": node,
        "message": message,
        "status": status,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "duration_ms": round(
            (perf_counter() - start_time) * 1000,
            2
        ),
        "details": details or {}
    }



# Error Handling Helper

def handle_node_error(node: str, error: Exception, start_time: float) -> dict:

    return {
        "status": "error",
        "error": f"{node}: {type(error).__name__}",
        "execution_trace": [
            create_trace(
                node=node,
                message="Node execution failed.",
                start_time=start_time,
                status="error",
                details={
                    "error_type": type(error).__name__
                }
            )
        ]
    }



# Node 1: Retrieve Documents

def retrieve_documents(state: AgentState) -> dict:

    start_time = perf_counter()

    try:

        retriever = get_retriever_service()

        result = retriever.retrieve_context(
            query=state["query"],
            document_id=state.get("document_id")
        )

        return {
            "chunks": result["chunks"],
            "context": result["context"],
            "sources": result["sources"],
            "total_chunks": result["total_chunks"],
            "has_context": result["has_context"],

            # Reset previous evaluation
            "relevant": False,
            "grounded": False,

            "execution_trace": [
                create_trace(
                    node="retrieve_documents",
                    message=(
                        f"Retrieved "
                        f"{result['total_chunks']} chunks."
                    ),
                    start_time=start_time,
                    details={
                        "query": state["query"],
                        "total_chunks": result["total_chunks"],
                        "has_context": result["has_context"]
                    }
                )
            ]
        }

    except Exception as error:

        return handle_node_error(
            "retrieve_documents",
            error,
            start_time
        )



# Node 2: Grade Relevance

def grade_relevance(state: AgentState) -> dict:

    start_time = perf_counter()

    try:

        context = state.get("context", "")

        if not context.strip():

            relevant = False
            reason = "No relevant chunks were retrieved."

        else:

            llm_service = get_llm_service()

            grade = llm_service.grade_relevance(
                question=state["question"],
                context=context
            )

            relevant = grade.relevant
            reason = grade.reason

        return {
            "relevant": relevant,
            "relevance_reason": reason,

            "execution_trace": [
                create_trace(
                    node="grade_relevance",
                    message=(
                        "Context is sufficient."
                        if relevant
                        else "Context is insufficient."
                    ),
                    start_time=start_time,
                    details={
                        "relevant": relevant,
                        "reason": reason
                    }
                )
            ]
        }

    except Exception as error:

        return handle_node_error(
            "grade_relevance",
            error,
            start_time
        )


# Node 3: Rewrite Query

def rewrite_query(state: AgentState) -> dict:

    start_time = perf_counter()

    try:

        llm_service = get_llm_service()

        previous_query = state["query"]

        rewritten_query = llm_service.rewrite_query(
            question=state["question"],
            previous_query=previous_query
        )

        retries = state.get(
            "retrieval_retries", 0
        ) + 1

        return {
            "query": rewritten_query,
            "retrieval_retries": retries,

            "execution_trace": [
                create_trace(
                    node="rewrite_query",
                    message="Search query rewritten.",
                    start_time=start_time,
                    details={
                        "previous_query": previous_query,
                        "rewritten_query": rewritten_query,
                        "retry": retries
                    }
                )
            ]
        }

    except Exception as error:

        return handle_node_error(
            "rewrite_query",
            error,
            start_time
        )

# Node 4: Generate Answer

def generate_answer(state: AgentState) -> dict:

    start_time = perf_counter()

    try:

        llm_service = get_llm_service()

        question = state["question"]

        # Include feedback when regenerating
        if state.get("generation_retries", 0) > 0:

            feedback = state.get(
                "hallucination_reason",
                ""
            )

            question = (
                f"Original question:\n{question}\n\n"
                f"Previous answer verification feedback:\n"
                f"{feedback}\n\n"
                "Correct the previous issues. "
                "Use only the supplied document context."
            )

        answer = llm_service.generate_answer(
            question=question,
            context=state["context"]
        )

        return {
            "answer": answer,
            "grounded": False,

            "execution_trace": [
                create_trace(
                    node="generate_answer",
                    message="Gemini generated an answer.",
                    start_time=start_time,
                    details={
                        "answer_length": len(answer),
                        "generation_retry": state.get(
                            "generation_retries", 0
                        )
                    }
                )
            ]
        }

    except Exception as error:

        return handle_node_error(
            "generate_answer",
            error,
            start_time
        )


# Citation Validation

def validate_citations(answer: str, sources: list[dict]) -> tuple[bool, str]:

    cited_ids = {
        int(source_id)
        for source_id in re.findall(
            r"\[Source\s+(\d+)\]",
            answer,
            flags=re.IGNORECASE
        )
    }

    available_ids = {
        source["source_id"]
        for source in sources
    }

    if not cited_ids:

        return False, "Answer contains no valid citations."

    invalid_ids = cited_ids - available_ids

    if invalid_ids:

        return (
            False,
            f"Invalid source citations: "
            f"{sorted(invalid_ids)}"
        )

    return True, "Source citation IDs are valid."

# Node 5: Verify Answer

def verify_answer(state: AgentState) -> dict:

    start_time = perf_counter()

    try:

        answer = state.get("answer", "")
        context = state.get("context", "")

        # First perform deterministic validation
        citations_valid, citation_reason = (
            validate_citations(
                answer=answer,
                sources=state.get("sources", [])
            )
        )

        if not citations_valid:

            grounded = False
            reason = citation_reason

        else:

            # Then perform LLM-based verification
            llm_service = get_llm_service()

            grade = llm_service.grade_hallucination(
                answer=answer,
                context=context
            )

            grounded = grade.grounded
            reason = grade.reason

        return {
            "grounded": grounded,
            "hallucination_reason": reason,

            "execution_trace": [
                create_trace(
                    node="verify_answer",
                    message=(
                        "Answer verification passed."
                        if grounded
                        else "Answer verification failed."
                    ),
                    start_time=start_time,
                    details={
                        "grounded": grounded,
                        "citations_valid": citations_valid,
                        "reason": reason
                    }
                )
            ]
        }

    except Exception as error:

        return handle_node_error(
            "verify_answer",
            error,
            start_time
        )


# Node 6: Retry Generation

def retry_generation(state: AgentState) -> dict:

    start_time = perf_counter()

    retries = state.get(
        "generation_retries", 0
    ) + 1

    return {
        "generation_retries": retries,

        "execution_trace": [
            create_trace(
                node="retry_generation",
                message="Retrying answer generation.",
                start_time=start_time,
                details={
                    "retry": retries,
                    "reason": state.get(
                        "hallucination_reason"
                    )
                }
            )
        ]
    }


# Node 7: Finalize Successful Answer

def finalize_answer(state: AgentState) -> dict:

    start_time = perf_counter()

    # Keep only sources cited in the final answer
    cited_ids = {
        int(source_id)
        for source_id in re.findall(
            r"\[Source\s+(\d+)\]",
            state["answer"],
            flags=re.IGNORECASE
        )
    }

    cited_sources = [
        source
        for source in state.get("sources", [])
        if source["source_id"] in cited_ids
    ]

    return {
        "status": "success",
        "sources": cited_sources,
        "error": None,

        "execution_trace": [
            create_trace(
                node="finalize_answer",
                message="Verified answer finalized.",
                start_time=start_time,
                details={
                    "total_sources": len(cited_sources)
                }
            )
        ]
    }


# Node 8: Fallback Response

def fallback_response(state: AgentState) -> dict:

    start_time = perf_counter()

    if state.get("status") == "error":

        answer = (
            "An error occurred while processing your "
            "question. Please try again."
        )

        reason = "Workflow execution error."
        status = "error"

    elif not state.get("relevant", False):

        answer = (
            "I could not find sufficient information "
            "in the uploaded documents to answer your "
            "question. Please try rephrasing your "
            "question or uploading a relevant document."
        )

        reason = "Retrieval retries exhausted."
        status = "fallback"

    else:

        answer = (
            "I found related information, but I could "
            "not verify a reliable answer against the "
            "document context. Please try rephrasing "
            "your question."
        )

        reason = "Answer generation retries exhausted."
        status = "fallback"

    return {
        "answer": answer,
        "status": status,
        "sources": [],
        "grounded": False,

        "execution_trace": [
            create_trace(
                node="fallback_response",
                message=reason,
                start_time=start_time,
                status=status
            )
        ]
    }