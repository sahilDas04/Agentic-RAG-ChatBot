from uuid import uuid4
from unittest.mock import MagicMock
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.database.database import get_db
from app.routes import documents
from app.services.document_deletion import (
    DocumentDeletionError,
    DocumentBusyError,
    DocumentNotFoundError,
)
from app.utils.document_paths import (
    DocumentPathError,
)
from app.utils.provider_config import (
    ProviderConfigurationError,
)


@pytest.fixture
def deletion_api(monkeypatch):

    document_id = str(uuid4())

    db = MagicMock()

    db.get.return_value = MagicMock()

    service = MagicMock()

    service.delete_document.return_value = {
        "message": "Document deleted successfully.",
        "document_id": document_id,
        "deleted_chunks": 3,
    }

    service_class = MagicMock(
        return_value=service
    )

    monkeypatch.setattr(
        documents,
        "DocumentDeletionService",
        service_class,
    )

    app = FastAPI()

    app.include_router(documents.router)

    app.dependency_overrides[get_db] = (
        lambda: db
    )

    with TestClient(app) as client:

        yield (
            client,
            document_id,
            db,
            service,
            service_class,
        )

    app.dependency_overrides.clear()


def test_successful_deletion(deletion_api):

    client, document_id, _, service, _ = (
        deletion_api
    )

    response = client.delete(
        f"/api/documents/{document_id}"
    )

    assert response.status_code == 200

    assert response.json() == {
        "message": "Document deleted successfully.",
        "document_id": document_id,
        "deleted_chunks": 3,
    }

    service.delete_document.assert_called_once_with(
        document_id=document_id
    )


def test_document_not_found(deletion_api):

    client, document_id, db, _, service_class = (
        deletion_api
    )

    db.get.return_value = None

    response = client.delete(
        f"/api/documents/{document_id}"
    )

    assert response.status_code == 404

    service_class.assert_not_called()


def test_document_removed_before_service_call(
    deletion_api,
):

    client, document_id, _, service, _ = (
        deletion_api
    )

    service.delete_document.side_effect = (
        DocumentNotFoundError()
    )

    response = client.delete(
        f"/api/documents/{document_id}"
    )

    assert response.status_code == 404


def test_processing_document(deletion_api):

    client, document_id, _, service, _ = (
        deletion_api
    )

    service.delete_document.side_effect = (
        DocumentBusyError()
    )

    response = client.delete(
        f"/api/documents/{document_id}"
    )

    assert response.status_code == 409


def test_deletion_failure(deletion_api):

    client, document_id, _, service, _ = (
        deletion_api
    )

    service.delete_document.side_effect = (
        DocumentDeletionError()
    )

    response = client.delete(
        f"/api/documents/{document_id}"
    )

    assert response.status_code == 500


def test_unsafe_path(deletion_api):

    client, document_id, _, service, _ = (
        deletion_api
    )

    service.delete_document.side_effect = (
        DocumentPathError()
    )

    response = client.delete(
        f"/api/documents/{document_id}"
    )

    assert response.status_code == 500

    assert response.json()["detail"] == (
        "Document storage path could not be validated."
    )


def test_invalid_provider_configuration(
    deletion_api,
):

    client, document_id, _, _, service_class = (
        deletion_api
    )

    service_class.side_effect = (
        ProviderConfigurationError()
    )

    response = client.delete(
        f"/api/documents/{document_id}"
    )

    assert response.status_code == 503


def test_sensitive_error_not_exposed(
    deletion_api,
):

    client, document_id, _, service, _ = (
        deletion_api
    )

    service.delete_document.side_effect = (
        RuntimeError("private-test-secret")
    )

    response = client.delete(
        f"/api/documents/{document_id}"
    )

    assert response.status_code == 500

    assert "private-test-secret" not in (
        response.text
    )
