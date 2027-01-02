from unittest.mock import MagicMock
import pytest
from app.services.local_storage import (
    LocalStorageService,
)
from app.services.supabase_storage import (
    SupabaseStorageService,
)
from app.services.storage_base import (
    StorageError,
)


def test_local_file_exists(tmp_path):

    storage = LocalStorageService(
        root_path=tmp_path
    )

    storage.upload_file(
        object_path="documents/sample.txt",
        content=b"Test document",
        content_type="text/plain",
    )

    assert storage.file_exists(
        "documents/sample.txt"
    ) is True


def test_local_missing_file(tmp_path):

    storage = LocalStorageService(
        root_path=tmp_path
    )

    assert storage.file_exists(
        "documents/missing.txt"
    ) is False


def test_local_file_removed(tmp_path):

    storage = LocalStorageService(
        root_path=tmp_path
    )

    path = "documents/sample.txt"

    storage.upload_file(
        object_path=path,
        content=b"Test document",
        content_type="text/plain",
    )

    storage.delete_file(path)

    assert storage.file_exists(path) is False


@pytest.fixture
def cloud_storage():

    storage = SupabaseStorageService.__new__(
        SupabaseStorageService
    )

    storage.bucket = MagicMock()

    return storage


def test_cloud_file_exists(cloud_storage):

    cloud_storage.bucket.list.return_value = [
        {"name": "original.txt"}
    ]

    assert cloud_storage.file_exists(
        "uploads/document-id/original.txt"
    ) is True


def test_cloud_missing_file(cloud_storage):

    cloud_storage.bucket.list.return_value = []

    assert cloud_storage.file_exists(
        "uploads/document-id/original.txt"
    ) is False


def test_cloud_exact_name_matching(cloud_storage):

    cloud_storage.bucket.list.return_value = [
        {"name": "another-original.txt"}
    ]

    assert cloud_storage.file_exists(
        "uploads/document-id/original.txt"
    ) is False


def test_cloud_listing_failure(cloud_storage):

    cloud_storage.bucket.list.side_effect = (
        RuntimeError("Storage unavailable")
    )

    with pytest.raises(StorageError):

        cloud_storage.file_exists(
            "uploads/document-id/original.txt"
        )


def test_cloud_paginated_listing(cloud_storage):

    cloud_storage.bucket.list.side_effect = [
        [
            {"name": f"file-{index}.txt"}
            for index in range(100)
        ],
        [{"name": "original.txt"}],
    ]

    assert cloud_storage.file_exists(
        "uploads/document-id/original.txt"
    ) is True

    assert (
        cloud_storage.bucket.list.call_count
        == 2
    )
