from collections.abc import Sequence
from app.config import settings
from app.utils.vector_utils import (
    validate_vector,
    normalize_vector,
)


def validate_pgvector_configuration() -> None:
    """Validate cloud embedding and pgvector compatibility."""

    if settings.PGVECTOR_DIMENSIONS <= 0:
        raise ValueError(
            "pgvector dimensions must be positive."
        )

    if (
        settings.PGVECTOR_DIMENSIONS
        != settings.GEMINI_EMBEDDING_DIMENSIONS
    ):
        raise ValueError(
            "Gemini and pgvector dimensions must match."
        )

    if settings.PGVECTOR_DISTANCE_METRIC != "cosine":
        raise ValueError(
            "Only cosine distance is currently supported."
        )

    if not -1.0 <= settings.GEMINI_SIMILARITY_THRESHOLD <= 1.0:
        raise ValueError(
            "Invalid Gemini similarity threshold."
        )

    if settings.TOP_K <= 0:
        raise ValueError(
            "TOP_K must be positive."
        )


def prepare_pgvector_embedding(
    vector: Sequence[float],
) -> list[float]:
    """Validate and normalize a vector for PostgreSQL."""

    validate_vector(
        vector,
        expected_dimensions=settings.PGVECTOR_DIMENSIONS,
    )

    return normalize_vector(
        vector,
        expected_dimensions=settings.PGVECTOR_DIMENSIONS,
    )


def similarity_to_distance(
    similarity: float,
) -> float:
    """Convert cosine similarity to cosine distance."""

    if not -1.0 <= similarity <= 1.0:
        raise ValueError("Invalid cosine similarity.")

    return 1.0 - similarity


def distance_to_similarity(
    distance: float,
) -> float:
    """Convert cosine distance to cosine similarity."""

    if not 0.0 <= distance <= 2.0:
        raise ValueError("Invalid cosine distance.")

    return 1.0 - distance


def get_pgvector_configuration() -> dict:
    """Return non-sensitive pgvector configuration."""

    validate_pgvector_configuration()

    return {
        "provider": "pgvector",
        "dimensions": settings.PGVECTOR_DIMENSIONS,
        "distance_metric": (
            settings.PGVECTOR_DISTANCE_METRIC
        ),
        "similarity_threshold": (
            settings.GEMINI_SIMILARITY_THRESHOLD
        ),
        "distance_threshold": similarity_to_distance(
            settings.GEMINI_SIMILARITY_THRESHOLD
        ),
        "top_k": settings.TOP_K,
    }
