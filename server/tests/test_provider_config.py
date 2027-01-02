from itertools import product
from unittest.mock import patch
import pytest
from app.config import settings
from app.utils.provider_config import (
    ProviderConfigurationError,
    validate_provider_configuration,
    get_application_provider_info,
    validate_application_readiness,
)


def configure_mode(monkeypatch, mode):

    configurations = {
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

    database, embedding, vector_store, storage = (
        configurations[mode]
    )

    monkeypatch.setattr(
        settings, "DATABASE_PROVIDER", database
    )

    monkeypatch.setattr(
        settings, "EMBEDDING_PROVIDER", embedding
    )

    monkeypatch.setattr(
        settings, "VECTOR_STORE_PROVIDER", vector_store
    )

    monkeypatch.setattr(
        settings, "STORAGE_PROVIDER", storage
    )


def test_local_configuration():

    assert validate_provider_configuration(
        "sqlite",
        "huggingface",
        "chroma",
        "local",
    ) == "local"


def test_cloud_configuration():

    assert validate_provider_configuration(
        "postgresql",
        "gemini",
        "pgvector",
        "supabase",
    ) == "cloud"


ALL_CONFIGURATIONS = list(
    product(
        ["sqlite", "postgresql"],
        ["huggingface", "gemini"],
        ["chroma", "pgvector"],
        ["local", "supabase"],
    )
)

VALID_CONFIGURATIONS = {
    ("sqlite", "huggingface", "chroma", "local"),
    ("postgresql", "gemini", "pgvector", "supabase"),
}

INVALID_CONFIGURATIONS = [
    configuration
    for configuration in ALL_CONFIGURATIONS
    if configuration not in VALID_CONFIGURATIONS
]


@pytest.mark.parametrize(
    "configuration",
    INVALID_CONFIGURATIONS,
)
def test_reject_mixed_configurations(configuration):

    with pytest.raises(ProviderConfigurationError):

        validate_provider_configuration(
            *configuration
        )


@pytest.mark.parametrize(
    "configuration",
    [
        ("mysql", "huggingface", "chroma", "local"),
        ("sqlite", "unknown", "chroma", "local"),
        ("sqlite", "huggingface", "unknown", "local"),
        ("sqlite", "huggingface", "chroma", "unknown"),
    ],
)
def test_reject_unknown_providers(configuration):

    with pytest.raises(ProviderConfigurationError):

        validate_provider_configuration(
            *configuration
        )


def test_provider_normalization():

    assert validate_provider_configuration(
        " SQLITE ",
        " HUGGINGFACE ",
        " CHROMA ",
        " LOCAL ",
    ) == "local"


def test_active_local_configuration(monkeypatch):

    configure_mode(monkeypatch, "local")

    assert validate_provider_configuration() == "local"


def test_active_cloud_configuration(monkeypatch):

    configure_mode(monkeypatch, "cloud")

    assert validate_provider_configuration() == "cloud"


def test_application_provider_info(monkeypatch):

    configure_mode(monkeypatch, "local")

    assert get_application_provider_info() == {
        "mode": "local",
        "database_provider": "sqlite",
        "embedding_provider": "huggingface",
        "vector_store_provider": "chroma",
        "storage_provider": "local",
        "configuration_valid": True,
    }


def test_local_readiness(monkeypatch):

    configure_mode(monkeypatch, "local")

    with patch(
        "app.utils.provider_config.validate_cloud_credentials"
    ) as credentials:

        with patch(
            "app.utils.provider_config.validate_pgvector_configuration"
        ) as pgvector:

            result = validate_application_readiness()

            assert result["mode"] == "local"

            credentials.assert_not_called()
            pgvector.assert_not_called()


def test_cloud_readiness(monkeypatch):

    configure_mode(monkeypatch, "cloud")

    with patch(
        "app.utils.provider_config.validate_cloud_credentials"
    ) as credentials:

        with patch(
            "app.utils.provider_config.validate_pgvector_configuration"
        ) as pgvector:

            result = validate_application_readiness()

            assert result["mode"] == "cloud"

            credentials.assert_called_once()
            pgvector.assert_called_once()


def test_cloud_readiness_failure(monkeypatch):

    configure_mode(monkeypatch, "cloud")

    with patch(
        "app.utils.provider_config.validate_cloud_credentials",
        side_effect=RuntimeError("Missing credentials"),
    ):

        with pytest.raises(RuntimeError):

            validate_application_readiness()
