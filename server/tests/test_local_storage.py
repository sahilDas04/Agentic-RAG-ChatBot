import pytest
from app.services.local_storage import (
    LocalStorageService,
)
from app.services.storage_base import (
    StorageError,
    StorageValidationError,
)


@pytest.fixture
def storage(tmp_path):

    return LocalStorageService(
        root_path=tmp_path
    )


def test_provider_name(storage):

    assert storage.get_provider_name() == "local"


def test_upload_file(storage):

    path = "uploads/test/original.txt"

    result = storage.upload_file(
        path,
        b"Local storage test",
        "text/plain",
    )

    assert result == path

    assert (
        storage.root / path
    ).exists()


def test_download_file(storage):

    path = "uploads/test/original.txt"

    content = b"Download validation"

    storage.upload_file(
        path,
        content,
        "text/plain",
    )

    assert storage.download_file(
        path
    ) == content


def test_delete_file(storage):

    path = "uploads/test/original.txt"

    storage.upload_file(
        path,
        b"Deletion validation",
        "text/plain",
    )

    storage.delete_file(path)

    assert not (
        storage.root / path
    ).exists()


def test_delete_missing_file(storage):

    storage.delete_file(
        "uploads/missing/original.txt"
    )


def test_download_missing_file(storage):

    with pytest.raises(StorageError):

        storage.download_file(
            "uploads/missing/original.txt"
        )


def test_duplicate_upload_rejected(storage):

    path = "uploads/test/original.txt"

    storage.upload_file(
        path,
        b"Original content",
        "text/plain",
    )

    with pytest.raises(StorageError):

        storage.upload_file(
            path,
            b"Replacement content",
            "text/plain",
        )

    assert storage.download_file(
        path
    ) == b"Original content"


def test_path_traversal_rejected(storage):

    with pytest.raises(StorageValidationError):

        storage.download_file(
            "../secret.txt"
        )


def test_invalid_content_type(storage):

    with pytest.raises(StorageValidationError):

        storage.upload_file(
            "uploads/test/original.txt",
            b"Sample text",
            "application/pdf",
        )
