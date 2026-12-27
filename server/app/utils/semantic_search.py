from collections.abc import Sequence
from app.utils.vector_utils import (
    cosine_similarity,
    validate_vector,
)


def rank_documents(
    query_vector: Sequence[float],
    document_vectors: Sequence[Sequence[float]],
    documents: Sequence[str],
    top_k: int = 5,
    threshold: float = 0.0,
) -> list[dict]:
    """
    Rank document embeddings using cosine similarity.

    Returns documents that satisfy the similarity
    threshold, ordered by highest similarity.
    """

    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    if not -1.0 <= threshold <= 1.0:
        raise ValueError(
            "Threshold must be between -1 and 1."
        )

    if len(documents) != len(document_vectors):
        raise ValueError(
            "Document count must match embedding count."
        )

    validate_vector(query_vector)

    results = []

    for index, (document, vector) in enumerate(
        zip(documents, document_vectors)
    ):
        similarity = cosine_similarity(
            query_vector,
            vector,
        )

        if similarity >= threshold:
            results.append({
                "index": index,
                "document": document,
                "similarity": similarity,
                "distance": 1.0 - similarity,
            })

    results.sort(
        key=lambda item: item["similarity"],
        reverse=True,
    )

    return results[:top_k]
