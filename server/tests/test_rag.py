from app.services.retriever import get_retriever_service
from app.services.llm import get_llm_service


def test_rag():

    retriever = get_retriever_service()
    llm_service = get_llm_service()

    print("=" * 60)
    print("END-TO-END RAG TEST")
    print("=" * 60)

    question = input("\nEnter your question: ").strip()

    if not question:
        print("Question cannot be empty.")
        return

    # Step 1: Retrieve context
    print("\n[1] Retrieving document context...")

    result = retriever.retrieve_context(
        query=question
    )

    print("Retrieved chunks:", result["total_chunks"])

    if not result["has_context"]:

        print("No relevant document context found.")

        return

    context = result["context"]

    # Step 2: Grade relevance
    print("\n[2] Checking context relevance...")

    relevance = llm_service.grade_relevance(
        question=question,
        context=context
    )

    print("Relevant:", relevance.relevant)
    print("Reason:", relevance.reason)

    if not relevance.relevant:

        print("Retrieved context is insufficient.")

        return

    # Step 3: Generate answer
    print("\n[3] Generating answer using Gemini...")

    answer = llm_service.generate_answer(
        question=question,
        context=context
    )

    # Step 4: Verify answer
    print("\n[4] Verifying factual grounding...")

    verification = llm_service.grade_hallucination(
        answer=answer,
        context=context
    )

    print("Grounded:", verification.grounded)
    print("Reason:", verification.reason)

    if not verification.grounded:

        print(
            "\nThe generated answer could not be "
            "verified against the document context."
        )

        return

    # Step 5: Display final answer
    print("\n" + "=" * 60)
    print("FINAL ANSWER")
    print("=" * 60)

    print(answer)

    # Step 6: Display retrieved sources
    print("\n" + "=" * 60)
    print("RETRIEVED SOURCES")
    print("=" * 60)

    for source in result["sources"]:

        print(
            f"[Source {source['source_id']}] "
            f"{source['file_name']} | "
            f"Page: {source['page']} | "
            f"Similarity: {source['similarity']}"
        )

    print("\nRAG execution completed successfully!")


if __name__ == "__main__":
    test_rag()