from app.services.retriever import get_retriever_service


def test_retriever():

    retriever = get_retriever_service()

    print("=" * 60)
    print("SEMANTIC RETRIEVAL TEST")
    print("=" * 60)

    # Accept user query
    query = input("\nEnter your question: ").strip()

    # Retrieve relevant context
    result = retriever.retrieve_context(query=query)

    print("\nQuery:", result["query"])
    print("Total retrieved chunks:", result["total_chunks"])
    print("Has context:", result["has_context"])

    if not result["has_context"]:

        print("\nNo relevant context found.")

        return

    # Display ranked results
    print("\n" + "=" * 60)
    print("RETRIEVED CHUNKS")
    print("=" * 60)

    for chunk in result["chunks"]:

        print(f"\nRank: {chunk['rank']}")

        print(
            f"Similarity: {chunk['similarity']:.4f}"
        )

        print(
            f"Distance: {chunk['distance']:.4f}"
        )

        print(
            "Source:",
            chunk["metadata"].get("source")
        )

        print(
            "Page:",
            chunk["metadata"].get("page")
        )

        print("\nContent:")
        print(chunk["content"])

        print("-" * 60)

    # Display formatted context
    print("\n" + "=" * 60)
    print("FORMATTED CONTEXT FOR LLM")
    print("=" * 60)

    print(result["context"])

    # Display citations
    print("\n" + "=" * 60)
    print("SOURCE CITATIONS")
    print("=" * 60)

    for source in result["sources"]:
        print(source)

    print("\nRetrieval completed successfully!")


if __name__ == "__main__":
    test_retriever()