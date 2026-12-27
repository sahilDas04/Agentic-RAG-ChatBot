import logging
from functools import lru_cache
from typing import Any
from app.config import settings

logger = logging.getLogger(__name__)


class EmbeddingProviderError(RuntimeError):
    """Raised when an embedding provider is invalid."""

    pass


@lru_cache(maxsize=2)
def _load_embedding_provider(provider: str) -> Any:
    """
    Lazily initialize the selected embedding provider.

    Only the selected provider is imported.
    """

    if provider == "gemini":
        from app.services.gemini_embeddings import (
            get_gemini_embedding_service,
        )

        logger.info(
            "Loading Gemini cloud embedding provider."
        )

        return get_gemini_embedding_service()

    if provider == "huggingface":
        from app.services.embeddings import (
            get_embedding_service,
        )

        logger.info(
            "Loading Hugging Face local embedding provider."
        )

        return get_embedding_service()

    raise EmbeddingProviderError(
        f"Unsupported embedding provider: {provider}"
    )


def get_embedding_provider(
    provider: str | None = None,
) -> Any:
    """
    Return the configured embedding provider.

    An explicit provider can be supplied for testing.
    """

    selected_provider = (
        settings.EMBEDDING_PROVIDER
        if provider is None
        else provider
    )

    selected_provider = (
        selected_provider.strip().lower()
    )

    return _load_embedding_provider(
        selected_provider
    )


def get_embedding_provider_info(
    provider: str | None = None,
) -> dict:
    """
    Return provider information without loading
    an embedding model.
    """

    selected_provider = (
        settings.EMBEDDING_PROVIDER
        if provider is None
        else provider
    )

    selected_provider = (
        selected_provider.strip().lower()
    )

    if selected_provider == "gemini":
        return {
            "provider": "gemini",
            "model": settings.GEMINI_EMBEDDING_MODEL,
            "dimensions": (
                settings.GEMINI_EMBEDDING_DIMENSIONS
            ),
            "execution": "cloud",
        }

    if selected_provider == "huggingface":
        return {
            "provider": "huggingface",
            "model": settings.EMBEDDING_MODEL,
            "dimensions": 384,
            "execution": "local",
        }

    raise EmbeddingProviderError(
        f"Unsupported embedding provider: "
        f"{selected_provider}"
    )


def clear_embedding_provider_cache() -> None:
    """Clear the factory-level provider cache."""

    _load_embedding_provider.cache_clear()
