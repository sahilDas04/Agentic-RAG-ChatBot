import math
from app.services.vector_store_base import (
    VectorStoreError,
)


def validate_search_parameters(
    top_k: int,
    threshold: float,
) -> None:

    if (
        not isinstance(top_k, int)
        or isinstance(top_k, bool)
        or top_k <= 0
    ):

        raise VectorStoreError(
            "Top-K must be a positive integer."
        )

    if (
        not isinstance(threshold, (int, float))
        or isinstance(threshold, bool)
        or not math.isfinite(threshold)
        or not -1.0 <= threshold <= 1.0
    ):

        raise VectorStoreError(
            "Similarity threshold must be between -1 and 1."
        )


def normalize_similarity_score(
    score: float,
    score_type: str,
) -> float:

    try:

        value = float(score)

    except (ValueError, TypeError):

        raise VectorStoreError(
            "Invalid vector search score."
        ) from None

    if not math.isfinite(value):

        raise VectorStoreError(
            "Vector search score must be finite."
        )

    if score_type == "distance":

        similarity = 1.0 - value

    elif score_type == "similarity":

        similarity = value

    else:

        raise VectorStoreError(
            "Unsupported vector score type."
        )

    # Allow small floating-point rounding differences.
    if not -1.000001 <= similarity <= 1.000001:

        raise VectorStoreError(
            "Vector similarity score is out of range."
        )

    return max(
        -1.0,
        min(1.0, similarity),
    )


def filter_and_rank_results(
    results: list,
    top_k: int,
    threshold: float,
    score_type: str,
) -> list:

    validate_search_parameters(
        top_k,
        threshold,
    )

    normalized_results = []

    for document, score in results:

        similarity = normalize_similarity_score(
            score,
            score_type,
        )

        if similarity >= threshold:

            normalized_results.append(
                (document, similarity)
            )

    normalized_results.sort(
        key=lambda item: item[1],
        reverse=True,
    )

    return normalized_results[:top_k]

def resolve_document_scope(
    document_id: str | None = None,
    allowed_document_ids: list[str] | None = None,
) -> list[str] | None:

    from app.services.vector_store_base import (
        VectorStoreError,
    )

    if document_id is not None:

        if (
            not isinstance(document_id, str)
            or not document_id.strip()
        ):

            raise VectorStoreError(
                "Invalid document ID."
            )

    # No explicit allowlist.
    if allowed_document_ids is None:

        if document_id is None:

            return None

        return [document_id]

    if not isinstance(allowed_document_ids, list):

        raise VectorStoreError(
            "Allowed document IDs must be a list."
        )

    if any(
        not isinstance(item, str)
        or not item.strip()
        for item in allowed_document_ids
    ):

        raise VectorStoreError(
            "Invalid allowed document ID."
        )

    # Remove duplicate IDs.
    selected_ids = list(
        dict.fromkeys(allowed_document_ids)
    )

    # Intersect the requested document with the allowlist.
    if document_id is not None:

        return (
            [document_id]
            if document_id in selected_ids
            else []
        )

    return selected_ids