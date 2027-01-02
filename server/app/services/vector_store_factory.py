from functools import lru_cache
from app.config import settings
from app.services.vector_store_base import (
    BaseVectorStoreService,
    VectorStoreConfigurationError,
)


SUPPORTED_PROVIDER_PAIRS = {
    "chroma": "huggingface",
    "pgvector": "gemini",
}


def get_vector_store_provider_name(
    provider: str | None = None,
) -> str:

    selected = (
        settings.VECTOR_STORE_PROVIDER
        if provider is None
        else provider
    )

    if not isinstance(selected, str):

        raise VectorStoreConfigurationError(
            "Invalid vector store provider."
        )

    selected = selected.strip().lower()

    if selected not in SUPPORTED_PROVIDER_PAIRS:

        raise VectorStoreConfigurationError(
            "Unsupported vector store provider."
        )

    return selected


def validate_vector_store_provider_pair(
    vector_store_provider: str,
    embedding_provider: str,
) -> None:

    selected = get_vector_store_provider_name(
        vector_store_provider
    )

    if not isinstance(embedding_provider, str):

        raise VectorStoreConfigurationError(
            "Invalid embedding provider."
        )

    embedding = (
        embedding_provider.strip().lower()
    )

    expected = SUPPORTED_PROVIDER_PAIRS[
        selected
    ]

    if embedding != expected:

        raise VectorStoreConfigurationError(
            f"Vector store '{selected}' requires "
            f"embedding provider '{expected}'."
        )


@lru_cache(maxsize=2)
def _load_vector_store_provider(
    provider: str,
) -> BaseVectorStoreService:

    if provider == "chroma":

        from app.services.chroma_adapter import (
            ChromaVectorStoreAdapter,
        )

        return ChromaVectorStoreAdapter()

    if provider == "pgvector":

        from app.services.pgvector_adapter import (
            PgVectorStoreAdapter,
        )

        return PgVectorStoreAdapter()

    raise VectorStoreConfigurationError(
        "Unsupported vector store provider."
    )


def get_vector_store_provider(
    provider: str | None = None,
) -> BaseVectorStoreService:

    selected = get_vector_store_provider_name(
        provider
    )

    # Validate the active application configuration.
    # Explicit provider selection is also supported
    # for independent development and testing.
    if provider is None:

        validate_vector_store_provider_pair(
            selected,
            settings.EMBEDDING_PROVIDER,
        )

    return _load_vector_store_provider(
        selected
    )


def get_vector_store_provider_info(
    provider: str | None = None,
) -> dict:

    selected = get_vector_store_provider_name(
        provider
    )

    if selected == "chroma":

        return {
            "provider": "chroma",

            "embedding_provider": "huggingface",

            "embedding_model": (
                settings.EMBEDDING_MODEL
            ),

            "dimensions": 384,

            "distance_metric": "cosine",

            "score_type": "similarity",

            "similarity_threshold": (
                settings.SIMILARITY_THRESHOLD
            ),

            "top_k": settings.TOP_K,

            "execution": "local",
        }

    return {
        "provider": "pgvector",

        "embedding_provider": "gemini",

        "embedding_model": (
            settings.GEMINI_EMBEDDING_MODEL
        ),

        "dimensions": (
            settings.PGVECTOR_DIMENSIONS
        ),

        "distance_metric": (
            settings.PGVECTOR_DISTANCE_METRIC
        ),

        "score_type": "similarity",

        "similarity_threshold": (
            settings.GEMINI_SIMILARITY_THRESHOLD
        ),

        "top_k": settings.TOP_K,

        "execution": "cloud",
    }


def clear_vector_store_provider_cache() -> None:

    _load_vector_store_provider.cache_clear()
