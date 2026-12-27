from types import SimpleNamespace
from unittest.mock import patch
import pytest
from google.genai import errors
from app.services.gemini_embeddings import (
    GeminiEmbeddingService,
    GeminiEmbeddingError,
)


@pytest.fixture
def service():
    with patch(
        "app.services.gemini_embeddings.genai.Client"
    ):
        instance = GeminiEmbeddingService()
        instance.max_retries = 2

        yield instance

        instance.close()


def make_api_error(code):
    return errors.APIError(
        code,
        {
            "error": {
                "code": code,
                "message": "Simulated API failure",
                "status": "TEST_ERROR",
            }
        },
    )


def make_success_response(dimensions):
    return SimpleNamespace(
        embeddings=[
            SimpleNamespace(
                values=[1.0] * dimensions
            )
        ]
    )


def test_temporary_error_recovery(service):
    service.client.models.embed_content.side_effect = [
        make_api_error(503),
        make_success_response(service.dimensions),
    ]

    with patch(
        "app.services.gemini_embeddings.time.sleep"
    ) as mock_sleep:

        vector = service.embed_query("Test question")

    assert len(vector) == service.dimensions

    assert (
        service.client.models.embed_content.call_count
        == 2
    )

    mock_sleep.assert_called_once_with(1)


def test_retry_limit_exhausted(service):
    service.client.models.embed_content.side_effect = (
        make_api_error(503)
    )

    with patch(
        "app.services.gemini_embeddings.time.sleep"
    ) as mock_sleep:

        with pytest.raises(GeminiEmbeddingError):
            service.embed_query("Test question")

    assert (
        service.client.models.embed_content.call_count
        == 3
    )

    assert mock_sleep.call_count == 2


@pytest.mark.parametrize(
    "status_code",
    [400, 401, 403, 429],
)
def test_non_retryable_errors(service, status_code):
    service.client.models.embed_content.side_effect = (
        make_api_error(status_code)
    )

    with patch(
        "app.services.gemini_embeddings.time.sleep"
    ) as mock_sleep:

        with pytest.raises(GeminiEmbeddingError):
            service.embed_query("Test question")

    assert (
        service.client.models.embed_content.call_count
        == 1
    )

    mock_sleep.assert_not_called()


def test_empty_api_response(service):
    service.client.models.embed_content.return_value = (
        SimpleNamespace(embeddings=[])
    )

    with pytest.raises(GeminiEmbeddingError):
        service.embed_query("Test question")


def test_invalid_api_vector(service):
    service.client.models.embed_content.return_value = (
        SimpleNamespace(
            embeddings=[
                SimpleNamespace(values=[1.0, 2.0])
            ]
        )
    )

    with pytest.raises(GeminiEmbeddingError):
        service.embed_query("Test question")


def test_unexpected_api_failure(service):
    service.client.models.embed_content.side_effect = (
        RuntimeError("Simulated unexpected failure")
    )

    with pytest.raises(GeminiEmbeddingError):
        service.embed_query("Test question")

    assert (
        service.client.models.embed_content.call_count
        == 1
    )


def test_api_error_does_not_expose_sensitive_message(
    service,
):
    sensitive_value = "simulated-sensitive-value"

    service.client.models.embed_content.side_effect = (
        RuntimeError(sensitive_value)
    )

    with pytest.raises(GeminiEmbeddingError) as error:
        service.embed_query("Test question")

    assert sensitive_value not in str(error.value)
