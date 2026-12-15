import numpy as np

from app.services.embeddings import get_embedding_service


def test_similarity():

    service = get_embedding_service()

    sentences = [
        "Machine learning enables computers to learn from data.",
        "Artificial intelligence models learn from examples.",
        "Random Forest combines multiple decision trees.",
        "Cricket is a popular outdoor sport.",
        "Pizza is a popular Italian food."
    ]

    query = "How do computers learn from data?"

    document_vectors = service.embed_documents(
        sentences
    )

    query_vector = service.embed_query(query)

    scores = np.dot(
        np.array(document_vectors),
        np.array(query_vector)
    )

    ranked_results = sorted(
        zip(sentences, scores),
        key=lambda item: item[1],
        reverse=True
    )

    print("Query:", query)

    print("\nSEMANTIC SIMILARITY RESULTS")
    print("=" * 60)

    for rank, (sentence, score) in enumerate(
        ranked_results,
        start=1
    ):

        print(f"\nRank: {rank}")
        print(f"Sentence: {sentence}")
        print(f"Similarity: {score:.4f}")


if __name__ == "__main__":
    test_similarity()