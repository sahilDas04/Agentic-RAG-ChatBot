from app.config import settings
from app.database.engine_factory import (
    get_database_provider,
)
from app.services.storage_factory import (
    get_storage_provider_name,
)
from app.services.vector_store_factory import (
    get_vector_store_provider_name,
    validate_vector_store_provider_pair,
)
from app.utils.cloud_readiness import (
    validate_cloud_credentials,
)
from app.utils.pgvector_utils import (
    validate_pgvector_configuration,
)


class ProviderConfigurationError(RuntimeError):
    """Invalid application provider configuration."""


SUPPORTED_CONFIGURATIONS = {
    "local": (
        "sqlite",
        "huggingface",
        "chroma",
        "local",
    ),
    "cloud": (
        "postgresql",
        "gemini",
        "pgvector",
        "supabase",
    ),
}


def validate_provider_configuration(
    database_provider: str | None = None,
    embedding_provider: str | None = None,
    vector_store_provider: str | None = None,
    storage_provider: str | None = None,
) -> str:

    try:

        database = get_database_provider(
            database_provider
        )

        embedding = (
            settings.EMBEDDING_PROVIDER
            if embedding_provider is None
            else embedding_provider
        )

        if not isinstance(embedding, str):
            raise ProviderConfigurationError(
                "Invalid embedding provider."
            )

        embedding = embedding.strip().lower()

        vector_store = get_vector_store_provider_name(
            vector_store_provider
        )

        storage = get_storage_provider_name(
            storage_provider
        )

        validate_vector_store_provider_pair(
            vector_store,
            embedding,
        )

    except ProviderConfigurationError:
        raise

    except Exception as error:
        raise ProviderConfigurationError(
            "Invalid application provider configuration."
        ) from error

    configuration = (
        database,
        embedding,
        vector_store,
        storage,
    )

    for mode, supported in SUPPORTED_CONFIGURATIONS.items():

        if configuration == supported:
            return mode

    raise ProviderConfigurationError(
        "Unsupported provider combination. "
        "Use a complete local or cloud configuration."
    )


def get_application_provider_info() -> dict:

    mode = validate_provider_configuration()

    return {
        "mode": mode,
        "database_provider": get_database_provider(),
        "embedding_provider": (
            settings.EMBEDDING_PROVIDER.strip().lower()
        ),
        "vector_store_provider": (
            get_vector_store_provider_name()
        ),
        "storage_provider": (
            get_storage_provider_name()
        ),
        "configuration_valid": True,
    }


def validate_application_readiness() -> dict:

    information = get_application_provider_info()

    if information["mode"] == "cloud":

        validate_cloud_credentials()

        validate_pgvector_configuration()

    return information
