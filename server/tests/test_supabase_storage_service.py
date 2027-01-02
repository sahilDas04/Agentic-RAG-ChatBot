from types import SimpleNamespace
from unittest.mock import patch
import pytest
from app.config import settings
from app.services.supabase_storage import (
    SupabaseStorageService,
)
from app.services.storage_base import (
    StorageError,
    StorageValidationError,
)


@pytest.fixture
def storage():

    with patch(
        "app.services.supabase_storage.create_client"
    ) as mock_client:

        service = SupabaseStorageService()

        yield service


def test_provider_name(storage):

    assert (
        storage.get_provider_name()
        == "supabase"
    )


def test_bucket_configuration(storage):

    assert (
        storage.bucket_name
        == settings.SUPABASE_BUCKET
    )


def test_upload_file(storage):

    path = "uploads/test/original.txt"

    content = b"Storage unit test"

    result = storage.upload_file(
        path,
        content,
        "text/plain",
    )

    assert result == path

    storage.bucket.upload.assert_called_once_with(
        path=path,
        file=content,
        file_options={
            "content-type": "text/plain",
            "upsert": "false",
        },
    )


def test_download_file(storage):

    storage.bucket.download.return_value = (
        b"Test content"
    )

    result = storage.download_file(
        "uploads/test/original.txt"
    )

    assert result == b"Test content"


def test_delete_file(storage):

    path = "uploads/test/original.txt"

    storage.delete_file(path)

    storage.bucket.remove.assert_called_once_with(
        [path]
    )


def test_upload_error(storage):

    storage.bucket.upload.side_effect = (
        RuntimeError("Simulated remote error")
    )

    with pytest.raises(
        StorageError,
        match="Cloud document upload failed",
    ):

        storage.upload_file(
            "uploads/test/original.txt",
            b"Test content",
            "text/plain",
        )


def test_download_error(storage):

    storage.bucket.download.side_effect = (
        RuntimeError("Simulated remote error")
    )

    with pytest.raises(StorageError):

        storage.download_file(
            "uploads/test/original.txt"
        )


def test_delete_error(storage):

    storage.bucket.remove.side_effect = (
        RuntimeError("Simulated remote error")
    )

    with pytest.raises(StorageError):

        storage.delete_file(
            "uploads/test/original.txt"
        )


def test_private_bucket(storage):

    storage.client.storage.get_bucket.return_value = (
        SimpleNamespace(
            id=settings.SUPABASE_BUCKET,
            public=False,
        )
    )

    assert storage.check_bucket() is True


def test_public_bucket_rejected(storage):

    storage.client.storage.get_bucket.return_value = (
        SimpleNamespace(
            id=settings.SUPABASE_BUCKET,
            public=True,
        )
    )

    assert storage.check_bucket() is False


def test_unsafe_path_rejected(storage):

    with pytest.raises(StorageValidationError):

        storage.download_file(
            "../secret.txt"
        )

    storage.bucket.download.assert_not_called()


def test_sensitive_error_not_exposed(storage):

    storage.bucket.upload.side_effect = (
        RuntimeError(
            "secret-key-sensitive-information"
        )
    )

    with pytest.raises(StorageError) as error:

        storage.upload_file(
            "uploads/test/original.txt",
            b"Test content",
            "text/plain",
        )

    assert (
        "secret-key-sensitive-information"
        not in str(error.value)
    )
