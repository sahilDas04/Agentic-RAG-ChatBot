from app.config import settings
from app.utils.pgvector_utils import (
    validate_pgvector_configuration,
)


class CloudReadinessError(RuntimeError):
    """Raised when cloud configuration is invalid."""

    pass


def has_secret(value) -> bool:
    """Check whether a secret exists without exposing it."""

    if hasattr(value, "get_secret_value"):
        value = value.get_secret_value()

    return bool(value and str(value).strip())


def validate_provider_pair(
    embedding_provider: str,
    vector_store_provider: str,
) -> None:
    """Prevent incompatible embedding and storage providers."""

    pair = (
        embedding_provider.strip().lower(),
        vector_store_provider.strip().lower(),
    )

    supported_pairs = {
        ("huggingface", "chroma"),
        ("gemini", "pgvector"),
    }

    if pair not in supported_pairs:
        raise CloudReadinessError(
            f"Incompatible provider configuration: {pair}"
        )


def validate_cloud_credentials() -> None:
    """Verify required cloud credentials are configured."""

    required_settings = {
        "GOOGLE_API_KEY": settings.GOOGLE_API_KEY,
        "SUPABASE_URL": settings.SUPABASE_URL,
        "SUPABASE_SECRET_KEY": settings.SUPABASE_SECRET_KEY,
        "SUPABASE_DATABASE_URL": settings.SUPABASE_DATABASE_URL,
        "SUPABASE_BUCKET": settings.SUPABASE_BUCKET,
    }

    missing = [
        name
        for name, value in required_settings.items()
        if not has_secret(value)
    ]

    if missing:
        raise CloudReadinessError(
            "Missing required settings: "
            + ", ".join(missing)
        )

    if not settings.SUPABASE_URL.startswith("https://"):
        raise CloudReadinessError(
            "Supabase URL must use HTTPS."
        )


def validate_cloud_readiness() -> dict:
    """Validate cloud embedding configuration."""

    validate_provider_pair(
        settings.EMBEDDING_PROVIDER,
        settings.VECTOR_STORE_PROVIDER,
    )

    validate_provider_pair(
        "gemini",
        "pgvector",
    )

    validate_cloud_credentials()

    validate_pgvector_configuration()

    return {
        "configuration_valid": True,
        "credentials_configured": True,
        "active_embedding_provider": (
            settings.EMBEDDING_PROVIDER
        ),
        "active_vector_store": (
            settings.VECTOR_STORE_PROVIDER
        ),
        "target_embedding_provider": "gemini",
        "target_vector_store": "pgvector",
        "embedding_model": (
            settings.GEMINI_EMBEDDING_MODEL
        ),
        "dimensions": (
            settings.GEMINI_EMBEDDING_DIMENSIONS
        ),
        "similarity_threshold": (
            settings.GEMINI_SIMILARITY_THRESHOLD
        ),
        "distance_metric": (
            settings.PGVECTOR_DISTANCE_METRIC
        ),
        "top_k": settings.TOP_K,
    }
