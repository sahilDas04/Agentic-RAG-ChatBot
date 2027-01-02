from uuid import uuid4
import pytest
from app.services.supabase_storage import (
    SupabaseStorageService,
)
from app.services.storage_base import (
    StorageError,
    build_storage_path,
)


@pytest.fixture(scope="module")
def storage():

    return SupabaseStorageService()


@pytest.fixture
def object_path(storage):

    path = build_storage_path(
        str(uuid4()),
        "sample.txt",
        prefix="integration-tests",
    )

    yield path

    storage.delete_file(path)


def test_private_bucket(storage):

    assert storage.check_bucket() is True


def test_cloud_upload_download(
    storage,
    object_path,
):

    content = (
        b"Agentic RAG cloud storage integration test."
    )

    result = storage.upload_file(
        object_path,
        content,
        "text/plain",
    )

    assert result == object_path

    assert storage.download_file(
        object_path
    ) == content


def test_cloud_file_persistence(
    storage,
    object_path,
):

    content = b"Persistent document content"

    storage.upload_file(
        object_path,
        content,
        "text/plain",
    )

    # Create an independent Supabase client.
    second_storage = SupabaseStorageService()

    downloaded = second_storage.download_file(
        object_path
    )

    assert downloaded == content


def test_cloud_duplicate_upload(
    storage,
    object_path,
):

    original = b"Original document"

    storage.upload_file(
        object_path,
        original,
        "text/plain",
    )

    with pytest.raises(StorageError):

        storage.upload_file(
            object_path,
            b"Replacement document",
            "text/plain",
        )

    assert storage.download_file(
        object_path
    ) == original


def test_cloud_file_deletion(
    storage,
    object_path,
):

    storage.upload_file(
        object_path,
        b"Delete this test document",
        "text/plain",
    )

    storage.delete_file(object_path)

    with pytest.raises(StorageError):

        storage.download_file(
            object_path
        )