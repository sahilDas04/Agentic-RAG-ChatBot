from app.config import settings
from app.services.vector_store import get_vector_store_service


def debug_retrieval():

    vector_store = get_vector_store_service()

    print("=" * 60)
    print("RETRIEVAL DEBUGGING")
    print("=" * 60)

    print("Collection:", settings.COLLECTION_NAME)
    print("Storage path:", settings.CHROMA_PATH)
    print("Total stored chunks:", vector_store.count())
    print("Similarity threshold:", settings.SIMILARITY_THRESHOLD)

    query = input("\nEnter your question: ").strip()

    results = vector_store.similarity_search_with_score(
        query=query,
        k=5
    )

    print("\nRaw results:", len(results))

    for rank, (document, distance) in enumerate(
        results,
        start=1
    ):

        similarity = 1 - distance

        print("\n" + "-" * 60)
        print("Rank:", rank)
        print("Source:", document.metadata.get("source"))
        print("Page:", document.metadata.get("page"))
        print(f"Distance: {distance:.4f}")
        print(f"Similarity: {similarity:.4f}")

        if similarity >= settings.SIMILARITY_THRESHOLD:
            print("Status: ACCEPTED")
        else:
            print("Status: REJECTED")

        print("\nContent:")
        print(document.page_content[:500])


if __name__ == "__main__":
    debug_retrieval()