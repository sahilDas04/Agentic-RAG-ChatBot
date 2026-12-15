from functools import lru_cache
from time import perf_counter
from langgraph.graph import StateGraph, START, END
from app.config import settings
from app.agents.state import AgentState
from app.agents.nodes import (
    retrieve_documents,
    grade_relevance,
    rewrite_query,
    generate_answer,
    verify_answer,
    retry_generation,
    finalize_answer,
    fallback_response
)
from app.agents.edges import (
    route_after_retrieval,
    route_after_relevance,
    route_after_rewrite,
    route_after_generation,
    route_after_verification
)


class AgenticRAG:

    def __init__(self):

        self.graph = self.build_graph()

    # Build LangGraph

    @staticmethod
    def build_graph():

        workflow = StateGraph(AgentState)

        # Register all nodes
        workflow.add_node(
            "retrieve_documents",
            retrieve_documents
        )

        workflow.add_node(
            "grade_relevance",
            grade_relevance
        )

        workflow.add_node(
            "rewrite_query",
            rewrite_query
        )

        workflow.add_node(
            "generate_answer",
            generate_answer
        )

        workflow.add_node(
            "verify_answer",
            verify_answer
        )

        workflow.add_node(
            "retry_generation",
            retry_generation
        )

        workflow.add_node(
            "finalize_answer",
            finalize_answer
        )

        workflow.add_node(
            "fallback_response",
            fallback_response
        )

        # Entry point
        workflow.add_edge(
            START,
            "retrieve_documents"
        )

        # Retrieval routing
        workflow.add_conditional_edges(
            "retrieve_documents",
            route_after_retrieval
        )

        # Relevance routing
        workflow.add_conditional_edges(
            "grade_relevance",
            route_after_relevance
        )

        # Query rewriting loop
        workflow.add_conditional_edges(
            "rewrite_query",
            route_after_rewrite
        )

        # Answer generation routing
        workflow.add_conditional_edges(
            "generate_answer",
            route_after_generation
        )

        # Answer verification routing
        workflow.add_conditional_edges(
            "verify_answer",
            route_after_verification
        )

        # Answer regeneration loop
        workflow.add_edge(
            "retry_generation",
            "generate_answer"
        )

        # Exit points
        workflow.add_edge(
            "finalize_answer",
            END
        )

        workflow.add_edge(
            "fallback_response",
            END
        )

        return workflow.compile()

    # Execute Agentic RAG

    def run(self, question: str, document_id: str | None = None) -> dict:

        question = question.strip()

        if not question:

            raise ValueError(
                "Question cannot be empty."
            )

        if settings.MAX_RETRIES < 0:

            raise ValueError(
                "MAX_RETRIES cannot be negative."
            )

        start_time = perf_counter()

        initial_state: AgentState = {
            "question": question,
            "query": question,
            "document_id": document_id,

            "chunks": [],
            "context": "",
            "sources": [],
            "total_chunks": 0,
            "has_context": False,

            "relevant": False,
            "relevance_reason": "",

            "answer": "",

            "grounded": False,
            "hallucination_reason": "",

            "retrieval_retries": 0,
            "generation_retries": 0,
            "max_retries": settings.MAX_RETRIES,

            "execution_trace": [],

            "status": "running",
            "error": None,
            "execution_time_ms": 0.0
        }

        # Additional protection against infinite loops
        recursion_limit = max(
            25,
            6 * settings.MAX_RETRIES + 10
        )

        final_state = self.graph.invoke(
            initial_state,
            config={
                "recursion_limit": recursion_limit
            }
        )

        execution_time = round(
            (perf_counter() - start_time) * 1000,
            2
        )

        return {
            "question": final_state["question"],
            "final_query": final_state["query"],
            "document_id": final_state.get("document_id"),

            "answer": final_state.get("answer", ""),
            "sources": final_state.get("sources", []),

            "status": final_state.get("status"),
            "grounded": final_state.get("grounded", False),
            "relevant": final_state.get("relevant", False),

            "total_chunks": final_state.get(
                "total_chunks", 0
            ),

            "retrieval_retries": final_state.get(
                "retrieval_retries", 0
            ),

            "generation_retries": final_state.get(
                "generation_retries", 0
            ),

            "execution_trace": final_state.get(
                "execution_trace", []
            ),

            "execution_time_ms": execution_time,
            "error": final_state.get("error")
        }

    # Graph Visualization

    def get_graph(self):

        return self.graph

    def get_mermaid(self) -> str:

        return self.graph.get_graph().draw_mermaid()


@lru_cache(maxsize=1)
def get_agentic_rag() -> AgenticRAG:

    return AgenticRAG()