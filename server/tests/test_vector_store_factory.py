from unittest.mock import patch
import pytest
from app.config import settings
from app.services.vector_store_base import (
    VectorStoreConfigurationError,
)
from app.services.vector_store_factory import (
    get_vector_store_provider,
    get_vector_store_provider_name,
    get_vector_store_provider_info,
    validate_vector_store_provider_pair,
    clear_vector_store_provider_cache,
)


@pytest.fixture(autouse=True)
def reset_cache():

    clear_vector_store_provider_cache()

    yield

    clear_vector_store_provider_cache()


def test_default_provider():

    assert get_vector_store_provider_name() == (
        "chroma"
    )


def test_provider_normalization():

    assert get_vector_store_provider_name(
        " PGVECTOR "
    ) == "pgvector"


def test_unsupported_provider():

    with pytest.raises(
        VectorStoreConfigurationError
    ):

        get_vector_store_provider("unknown")


@pytest.mark.parametrize(
    "vector_provider, embedding_provider",
    [
        ("chroma", "huggingface"),
        ("pgvector", "gemini"),
    ],
)
def test_valid_provider_pairs(
    vector_provider,
    embedding_provider,
):

    validate_vector_store_provider_pair(
        vector_provider,
        embedding_provider,
    )


@pytest.mark.parametrize(
    "vector_provider, embedding_provider",
    [
        ("chroma", "gemini"),
        ("pgvector", "huggingface"),
    ],
)
def test_invalid_provider_pairs(
    vector_provider,
    embedding_provider,
):

    with pytest.raises(
        VectorStoreConfigurationError
    ):

        validate_vector_store_provider_pair(
            vector_provider,
            embedding_provider,
        )


def test_chroma_provider():

    with patch(
        "app.services.chroma_adapter."
        "ChromaVectorStoreAdapter"
    ) as mock_adapter:

        result = get_vector_store_provider(
            "chroma"
        )

        assert result is mock_adapter.return_value


def test_pgvector_provider():

    with patch(
        "app.services.pgvector_adapter."
        "PgVectorStoreAdapter"
    ) as mock_adapter:

        result = get_vector_store_provider(
            "pgvector"
        )

        assert result is mock_adapter.return_value


def test_provider_cache():

    with patch(
        "app.services.chroma_adapter."
        "ChromaVectorStoreAdapter"
    ) as mock_adapter:

        first = get_vector_store_provider(
            "chroma"
        )

        second = get_vector_store_provider(
            "chroma"
        )

        assert first is second

        mock_adapter.assert_called_once()


def test_cache_clear():

    with patch(
        "app.services.pgvector_adapter."
        "PgVectorStoreAdapter"
    ) as mock_adapter:

        get_vector_store_provider(
            "pgvector"
        )

        clear_vector_store_provider_cache()

        get_vector_store_provider(
            "pgvector"
        )

        assert mock_adapter.call_count == 2


def test_chroma_provider_info():

    info = get_vector_store_provider_info(
        "chroma"
    )

    assert info["dimensions"] == 384

    assert info["score_type"] == "similarity"

    assert info["execution"] == "local"


def test_pgvector_provider_info():

    info = get_vector_store_provider_info(
        "pgvector"
    )

    assert info["dimensions"] == 768

    assert info["score_type"] == "similarity"

    assert info["execution"] == "cloud"


def test_invalid_active_configuration(
    monkeypatch,
):

    monkeypatch.setattr(
        settings,
        "VECTOR_STORE_PROVIDER",
        "pgvector",
    )

    monkeypatch.setattr(
        settings,
        "EMBEDDING_PROVIDER",
        "huggingface",
    )

    with pytest.raises(
        VectorStoreConfigurationError
    ):

        get_vector_store_provider()


def test_valid_active_cloud_configuration(
    monkeypatch,
):

    monkeypatch.setattr(
        settings,
        "VECTOR_STORE_PROVIDER",
        "pgvector",
    )

    monkeypatch.setattr(
        settings,
        "EMBEDDING_PROVIDER",
        "gemini",
    )

    with patch(
        "app.services.pgvector_adapter."
        "PgVectorStoreAdapter"
    ) as mock_adapter:

        result = get_vector_store_provider()

        assert result is mock_adapter.return_value
