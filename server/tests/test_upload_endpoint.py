from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.config import settings
from app.database.database import get_db
from app.routes import upload
from app.services.document_processor import (
    DocumentProcessingError,
    DocumentExtractionError,
)
from app.utils.provider_config import (
    ProviderConfigurationError,
)


@pytest.fixture
def upload_environment(monkeypatch):

    monkeypatch.setattr(
        settings,
        "DOCUMENT_PROCESSOR_ENABLED",
        True,
    )

    monkeypatch.setattr(
        settings,
        "DATABASE_PROVIDER",
        "sqlite",
    )

    monkeypatch.setattr(
        settings,
        "EMBEDDING_PROVIDER",
        "huggingface",
    )

    monkeypatch.setattr(
        settings,
        "VECTOR_STORE_PROVIDER",
        "chroma",
    )

    monkeypatch.setattr(
        settings,
        "STORAGE_PROVIDER",
        "local",
    )

    db = MagicMock()

    processor = MagicMock()

    document_id = str(uuid4())

    processor.process_document.return_value = {
        "id": document_id,
        "file_name": "sample.txt",
        "file_type": "txt",
        "file_size": 17,
        "total_chunks": 1,
        "status": "ready",
        "created_at": datetime.now(timezone.utc),
    }

    processor_class = MagicMock(
        return_value=processor
    )

    monkeypatch.setattr(
        upload,
        "DocumentProcessor",
        processor_class,
    )

    legacy = MagicMock()

    legacy.return_value = {
        "message": "Document uploaded successfully.",
        "document": (
            processor.process_document.return_value
        ),
    }

    monkeypatch.setattr(
        upload,
        "legacy_upload_document",
        legacy,
    )

    app = FastAPI()

    app.include_router(upload.router)

    app.dependency_overrides[get_db] = (
        lambda: db
    )

    with TestClient(app) as client:

        yield (
            client,
            processor,
            processor_class,
            legacy,
            db,
        )

    app.dependency_overrides.clear()


def send_upload(
    client,
    content=b"Machine learning.",
    filename="sample.txt",
    content_type="text/plain",
):

    return client.post(
        "/api/upload",
        files={
            "file": (
                filename,
                content,
                content_type,
            )
        },
    )


def test_successful_upload(upload_environment):

    client, processor, _, _, _ = (
        upload_environment
    )

    response = send_upload(client)

    assert response.status_code == 201

    result = response.json()

    assert result["message"] == (
        "Document uploaded successfully."
    )

    assert result["document"]["status"] == "ready"

    processor.process_document.assert_called_once_with(
        content=b"Machine learning.",
        file_name="sample.txt",
    )


def test_response_schema(upload_environment):

    client, _, _, _, _ = upload_environment

    response = send_upload(client)

    assert response.status_code == 201

    document = response.json()["document"]

    expected_fields = {
        "id",
        "file_name",
        "file_type",
        "file_size",
        "total_chunks",
        "status",
        "created_at",
    }

    assert expected_fields.issubset(
        document.keys()
    )


def test_empty_upload(upload_environment):

    client, processor, _, _, _ = (
        upload_environment
    )

    response = send_upload(
        client,
        content=b"",
    )

    assert response.status_code == 400

    processor.process_document.assert_not_called()


def test_unsupported_extension(upload_environment):

    client, processor, _, _, _ = (
        upload_environment
    )

    response = send_upload(
        client,
        filename="sample.exe",
    )

    assert response.status_code == 400

    processor.process_document.assert_not_called()


def test_invalid_pdf_signature(upload_environment):

    client, processor, _, _, _ = (
        upload_environment
    )

    response = send_upload(
        client,
        content=b"Not a PDF",
        filename="sample.pdf",
        content_type="application/pdf",
    )

    assert response.status_code == 400

    processor.process_document.assert_not_called()


def test_invalid_txt_encoding(upload_environment):

    client, processor, _, _, _ = (
        upload_environment
    )

    response = send_upload(
        client,
        content=b"\xff\xfe\xff",
    )

    assert response.status_code == 400

    processor.process_document.assert_not_called()


def test_oversized_upload(
    upload_environment,
    monkeypatch,
):

    client, processor, _, _, _ = (
        upload_environment
    )

    monkeypatch.setattr(
        settings,
        "MAX_UPLOAD_SIZE_MB",
        1,
    )

    response = send_upload(
        client,
        content=b"a" * (1024 * 1024 + 1),
    )

    assert response.status_code == 413

    processor.process_document.assert_not_called()


def test_missing_file(upload_environment):

    client, _, _, _, _ = upload_environment

    response = client.post("/api/upload")

    assert response.status_code == 422


def test_extraction_failure(upload_environment):

    client, processor, _, _, _ = (
        upload_environment
    )

    processor.process_document.side_effect = (
        DocumentExtractionError(
            "Extraction failed"
        )
    )

    response = send_upload(client)

    assert response.status_code == 422


def test_processing_failure(upload_environment):

    client, processor, _, _, _ = (
        upload_environment
    )

    processor.process_document.side_effect = (
        DocumentProcessingError(
            "Internal indexing failure"
        )
    )

    response = send_upload(client)

    assert response.status_code == 500

    assert response.json()["detail"] == (
        "Document processing failed."
    )


def test_sensitive_error_not_exposed(
    upload_environment,
):

    client, processor, _, _, _ = (
        upload_environment
    )

    processor.process_document.side_effect = (
        RuntimeError("private-test-secret")
    )

    response = send_upload(client)

    assert response.status_code == 500

    assert "private-test-secret" not in (
        response.text
    )


def test_provider_configuration_failure(
    upload_environment,
    monkeypatch,
):

    client, _, processor_class, _, _ = (
        upload_environment
    )

    monkeypatch.setattr(
        upload,
        "validate_provider_configuration",
        MagicMock(
            side_effect=ProviderConfigurationError(
                "Invalid configuration"
            )
        ),
    )

    response = send_upload(client)

    assert response.status_code == 503

    processor_class.assert_not_called()


def test_legacy_pipeline_fallback(
    upload_environment,
    monkeypatch,
):

    client, _, processor_class, legacy, _ = (
        upload_environment
    )

    monkeypatch.setattr(
        settings,
        "DOCUMENT_PROCESSOR_ENABLED",
        False,
    )

    response = send_upload(client)

    assert response.status_code == 201

    legacy.assert_called_once()

    processor_class.assert_not_called()


def test_cloud_pipeline_disabled(
    upload_environment,
    monkeypatch,
):

    client, _, processor_class, legacy, _ = (
        upload_environment
    )

    monkeypatch.setattr(
        settings,
        "DOCUMENT_PROCESSOR_ENABLED",
        False,
    )

    monkeypatch.setattr(
        upload,
        "validate_provider_configuration",
        lambda: "cloud",
    )

    response = send_upload(client)

    assert response.status_code == 503

    legacy.assert_not_called()

    processor_class.assert_not_called()


def test_cloud_pipeline_enabled(
    upload_environment,
    monkeypatch,
):

    client, processor, _, legacy, _ = (
        upload_environment
    )

    monkeypatch.setattr(
        upload,
        "validate_provider_configuration",
        lambda: "cloud",
    )

    response = send_upload(client)

    assert response.status_code == 201

    processor.process_document.assert_called_once()

    legacy.assert_not_called()


def test_invalid_filename(upload_environment):

    client, processor, _, _, _ = (
        upload_environment
    )

    response = send_upload(
        client,
        filename="a" * 256 + ".txt",
    )

    assert response.status_code == 400

    processor.process_document.assert_not_called()
