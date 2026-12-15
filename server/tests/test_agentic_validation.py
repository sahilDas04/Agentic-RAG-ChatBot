from unittest.mock import patch, MagicMock

from app.config import settings
from app.agents.graph import get_agentic_rag

from app.services.llm import (
    RelevanceGrade,
    HallucinationGrade
)


# ==========================================
# Mock Retrieval Responses
# ==========================================

def relevant_context():

    return {
        "chunks": [
            {
                "content": (
                    "Random Forest combines "
                    "multiple decision trees."
                ),
                "metadata": {
                    "source": "sample.pdf",
                    "page": 1
                },
                "similarity": 0.90,
                "distance": 0.10,
                "rank": 1
            }
        ],
        "context": (
            "[Source 1]\n"
            "Document: sample.pdf\n"
            "Page: 1\n"
            "Content:\n"
            "Random Forest combines multiple "
            "decision trees."
        ),
        "sources": [
            {
                "source_id": 1,
                "file_name": "sample.pdf",
                "page": 1,
                "similarity": 0.90
            }
        ],
        "has_context": True,
        "total_chunks": 1
    }


def empty_context():

    return {
        "chunks": [],
        "context": "",
        "sources": [],
        "has_context": False,
        "total_chunks": 0
    }


# ==========================================
# Automated Validation
# ==========================================

def test_agentic_validation():

    mock_retriever = MagicMock()
    mock_llm = MagicMock()

    with (
        patch(
            "app.agents.nodes.get_retriever_service",
            return_value=mock_retriever
        ),
        patch(
            "app.agents.nodes.get_llm_service",
            return_value=mock_llm
        ),
        patch.object(
            settings,
            "MAX_RETRIES",
            2
        )
    ):

        # Default mock behavior
        mock_retriever.retrieve_context.return_value = (
            relevant_context()
        )

        mock_llm.grade_relevance.return_value = (
            RelevanceGrade(
                relevant=True,
                reason="Context is sufficient."
            )
        )

        mock_llm.generate_answer.return_value = (
            "Random Forest combines multiple "
            "decision trees. [Source 1]"
        )

        mock_llm.grade_hallucination.return_value = (
            HallucinationGrade(
                grounded=True,
                reason="Answer is supported."
            )
        )

        mock_llm.rewrite_query.return_value = (
            "Random Forest ensemble decision trees"
        )

        # Initialize Agentic RAG
        agent = get_agentic_rag()

        # ==================================
        # Test 1: Successful workflow
        # ==================================

        result = agent.run(
            question="What is Random Forest?"
        )

        assert result["status"] == "success", result
        assert result["grounded"]
        assert len(result["sources"]) == 1
        assert result["retrieval_retries"] == 0
        assert result["generation_retries"] == 0
        assert len(result["execution_trace"]) == 5
        assert result["error"] is None

        print("Test 1: Successful workflow passed!")

        # ==================================
        # Test 2: Query rewriting
        # ==================================

        mock_retriever.retrieve_context.side_effect = [
            empty_context(),
            relevant_context()
        ]

        result = agent.run(
            question="How does a group of trees work?"
        )

        assert result["status"] == "success", result
        assert result["retrieval_retries"] == 1
        assert result["grounded"]

        assert any(
            trace["node"] == "rewrite_query"
            for trace in result["execution_trace"]
        )

        assert result["question"] == (
            "How does a group of trees work?"
        )

        assert result["final_query"] == (
            "Random Forest ensemble decision trees"
        )

        print("Test 2: Query rewriting passed!")

        mock_retriever.retrieve_context.side_effect = None

        # ==================================
        # Test 3: Hallucination regeneration
        # ==================================

        mock_llm.grade_hallucination.side_effect = [
            HallucinationGrade(
                grounded=False,
                reason="Unsupported factual claim."
            ),
            HallucinationGrade(
                grounded=True,
                reason="Corrected answer is supported."
            )
        ]

        result = agent.run(
            question="What is Random Forest?"
        )

        assert result["status"] == "success", result
        assert result["generation_retries"] == 1
        assert result["grounded"]

        assert any(
            trace["node"] == "retry_generation"
            for trace in result["execution_trace"]
        )

        print("Test 3: Answer regeneration passed!")

        mock_llm.grade_hallucination.side_effect = None

        # ==================================
        # Test 4: Invalid citation
        # ==================================

        mock_llm.generate_answer.side_effect = [
            "Random Forest uses trees. [Source 99]",
            "Random Forest combines decision trees. [Source 1]"
        ]

        result = agent.run(
            question="What is Random Forest?"
        )

        assert result["status"] == "success", result
        assert result["generation_retries"] == 1
        assert result["grounded"]

        assert "[Source 99]" not in result["answer"]
        assert "[Source 1]" in result["answer"]

        print("Test 4: Citation validation passed!")

        mock_llm.generate_answer.side_effect = None

        # ==================================
        # Test 5: Retrieval retries exhausted
        # ==================================

        mock_retriever.retrieve_context.return_value = (
            empty_context()
        )

        result = agent.run(
            question="How do I prepare pizza?"
        )

        assert result["status"] == "fallback", result
        assert result["retrieval_retries"] == 2
        assert result["generation_retries"] == 0
        assert not result["sources"]
        assert not result["grounded"]

        assert any(
            trace["node"] == "fallback_response"
            for trace in result["execution_trace"]
        )

        print("Test 5: Retrieval fallback passed!")

        # ==================================
        # Test 6: Generation retries exhausted
        # ==================================

        mock_retriever.retrieve_context.return_value = (
            relevant_context()
        )

        mock_llm.grade_hallucination.return_value = (
            HallucinationGrade(
                grounded=False,
                reason="Answer is not supported."
            )
        )

        result = agent.run(
            question="What is Random Forest?"
        )

        assert result["status"] == "fallback", result
        assert result["generation_retries"] == 2
        assert not result["grounded"]
        assert not result["sources"]

        assert any(
            trace["node"] == "fallback_response"
            for trace in result["execution_trace"]
        )

        print("Test 6: Generation fallback passed!")

        # ==================================
        # Test 7: Empty question
        # ==================================

        try:

            agent.run(question="   ")

        except ValueError:

            print("Test 7: Input validation passed!")

        else:

            raise AssertionError(
                "Empty question was not rejected."
            )

    print("\n" + "=" * 60)
    print("ALL AGENTIC RAG VALIDATION CHECKS PASSED!")
    print("=" * 60)


if __name__ == "__main__":
    test_agentic_validation()