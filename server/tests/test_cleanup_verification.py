from unittest.mock import MagicMock
import pytest
from langchain_core.documents import Document
from app.utils.cleanup_verification import (
    CleanupVerificationError,
    verify_vector_cleanup,
    verify_storage_cleanup,
    verify_legacy_file_cleanup,
)


def test_empty_vectors_verified():

    vectors = MagicMock()

    vectors.get_document_chunks.return_value = []

    verify_vector_cleanup(
        vectors,
        "document-id",
    )


def test_remaining_vectors_rejected():

    vectors = MagicMock()

    vectors.get_document_chunks.return_value = [
        Document(page_content="Remaining chunk")
    ]

    with pytest.raises(CleanupVerificationError):

        verify_vector_cleanup(
            vectors,
            "document-id",
        )


def test_invalid_vector_response():

    vectors = MagicMock()

    vectors.get_document_chunks.return_value = None

    with pytest.raises(CleanupVerificationError):

        verify_vector_cleanup(
            vectors,
            "document-id",
        )


def test_vector_verification_failure():

    vectors = MagicMock()

    vectors.get_document_chunks.side_effect = (
        RuntimeError("Vector service unavailable")
    )

    with pytest.raises(RuntimeError):

        verify_vector_cleanup(
            vectors,
            "document-id",
        )


def test_missing_storage_object_verified():

    storage = MagicMock()

    storage.file_exists.return_value = False

    verify_storage_cleanup(
        storage,
        "documents/sample.txt",
    )


def test_existing_storage_object_rejected():

    storage = MagicMock()

    storage.file_exists.return_value = True

    with pytest.raises(CleanupVerificationError):

        verify_storage_cleanup(
            storage,
            "documents/sample.txt",
        )


def test_unknown_storage_state_rejected():

    storage = MagicMock()

    storage.file_exists.return_value = None

    with pytest.raises(CleanupVerificationError):

        verify_storage_cleanup(
            storage,
            "documents/sample.txt",
        )


def test_storage_verification_failure():

    storage = MagicMock()

    storage.file_exists.side_effect = (
        RuntimeError("Storage unavailable")
    )

    with pytest.raises(RuntimeError):

        verify_storage_cleanup(
            storage,
            "documents/sample.txt",
        )


def test_missing_legacy_file(tmp_path):

    verify_legacy_file_cleanup(
        tmp_path / "missing.txt"
    )


def test_existing_legacy_file(tmp_path):

    path = tmp_path / "sample.txt"

    path.write_text(
        "Existing document",
        encoding="utf-8",
    )

    with pytest.raises(CleanupVerificationError):

        verify_legacy_file_cleanup(path)
