from unittest.mock import patch
import pytest
from app.services.embedding_factory import (
    EmbeddingProviderError,
    get_embedding_provider,
    get_embedding_provider_info,
    clear_embedding_provider_cache,
)


@pytest.fixture(autouse=True)
def reset_factory_cache():
    clear_embedding_provider_cache()

    yield

    clear_embedding_provider_cache()


def test_default_provider():
    with patch(
        "app.services.embedding_factory.settings"
    ) as mock_settings:

        mock_settings.EMBEDDING_PROVIDER = "huggingface"

        with patch(
            "app.services.embedding_factory."
            "_load_embedding_provider"
        ) as mock_loader:

            get_embedding_provider()

            mock_loader.assert_called_once_with(
                "huggingface"
            )


def test_gemini_provider():
    with patch(
        "app.services.gemini_embeddings."
        "get_gemini_embedding_service"
    ) as mock_service:

        provider = get_embedding_provider("gemini")

        assert provider is mock_service.return_value

        mock_service.assert_called_once()


def test_huggingface_provider():
    with patch(
        "app.services.embeddings."
        "get_embedding_service"
    ) as mock_service:

        provider = get_embedding_provider(
            "huggingface"
        )

        assert provider is mock_service.return_value

        mock_service.assert_called_once()


def test_invalid_provider():
    with pytest.raises(EmbeddingProviderError):
        get_embedding_provider("invalid-provider")


def test_provider_name_normalization():
    with patch(
        "app.services.gemini_embeddings."
        "get_gemini_embedding_service"
    ) as mock_service:

        provider = get_embedding_provider(
            "  GEMINI  "
        )

        assert provider is mock_service.return_value


def test_gemini_provider_info():
    info = get_embedding_provider_info("gemini")

    assert info["provider"] == "gemini"
    assert info["dimensions"] == 768
    assert info["execution"] == "cloud"


def test_huggingface_provider_info():
    info = get_embedding_provider_info(
        "huggingface"
    )

    assert info["provider"] == "huggingface"
    assert info["dimensions"] == 384
    assert info["execution"] == "local"


def test_provider_caching():
    with patch(
        "app.services.gemini_embeddings."
        "get_gemini_embedding_service"
    ) as mock_service:

        first = get_embedding_provider("gemini")
        second = get_embedding_provider("gemini")

        assert first is second

        mock_service.assert_called_once()


def test_invalid_provider_info():
    with pytest.raises(EmbeddingProviderError):
        get_embedding_provider_info(
            "invalid-provider"
        )
