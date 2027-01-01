from uuid import uuid4
import pytest
from app.config import settings
from app.utils.document_paths import (
    resolve_document_path,
    DocumentPathError,
)

@pytest.fixture
def document_id():

    return str(uuid4())


def test_managed_local_path(document_id):

    path = (
        f"documents/{document_id}/original.txt"
    )

    result = resolve_document_path(
        document_id,
        f"local://{path}",
        "sample.txt",
        "local",
    )

    assert result == {
        "provider": "local",
        "object_path": path,
        "legacy": False,
    }


def test_cloud_path(document_id):

    path = (
        f"{settings.SUPABASE_STORAGE_PREFIX}/"
        f"{document_id}/original.pdf"
    )

    result = resolve_document_path(
        document_id,
        f"supabase://{path}",
        "sample.pdf",
        "cloud",
    )

    assert result["provider"] == "supabase"

    assert result["object_path"] == path

    assert result["legacy"] is False


def test_legacy_path(
    document_id,
    tmp_path,
    monkeypatch,
):

    monkeypatch.setattr(
        settings,
        "UPLOAD_PATH",
        str(tmp_path),
    )

    path = (
        tmp_path
        / document_id
        / "document.txt"
    )

    result = resolve_document_path(
        document_id,
        str(path),
        "sample.txt",
        "local",
    )

    assert result["legacy"] is True

    assert result["object_path"] == path.resolve()


def test_invalid_document_id():

    with pytest.raises(DocumentPathError):

        resolve_document_path(
            "invalid-id",
            "local://documents/sample.txt",
            "sample.txt",
            "local",
        )


def test_wrong_document_owner(document_id):

    another_id = str(uuid4())

    with pytest.raises(DocumentPathError):

        resolve_document_path(
            document_id,
            f"local://documents/{another_id}/original.txt",
            "sample.txt",
            "local",
        )


def test_path_traversal(document_id):

    with pytest.raises(DocumentPathError):

        resolve_document_path(
            document_id,
            f"local://documents/{document_id}/../sample.txt",
            "sample.txt",
            "local",
        )


def test_provider_mismatch(document_id):

    with pytest.raises(DocumentPathError):

        resolve_document_path(
            document_id,
            f"local://documents/{document_id}/original.txt",
            "sample.txt",
            "cloud",
        )


def test_unknown_provider(document_id):

    with pytest.raises(DocumentPathError):

        resolve_document_path(
            document_id,
            f"unknown://documents/{document_id}/original.txt",
            "sample.txt",
            "local",
        )


def test_legacy_path_in_cloud(document_id):

    with pytest.raises(DocumentPathError):

        resolve_document_path(
            document_id,
            "storage/uploads/document.txt",
            "sample.txt",
            "cloud",
        )


def test_legacy_path_outside_root(
    document_id,
    tmp_path,
    monkeypatch,
):

    monkeypatch.setattr(
        settings,
        "UPLOAD_PATH",
        str(tmp_path / "uploads"),
    )

    with pytest.raises(DocumentPathError):

        resolve_document_path(
            document_id,
            str(tmp_path / "private.txt"),
            "sample.txt",
            "local",
        )


def test_wrong_file_extension(document_id):

    with pytest.raises(DocumentPathError):

        resolve_document_path(
            document_id,
            f"local://documents/{document_id}/original.pdf",
            "sample.txt",
            "local",
        )


def test_empty_path(document_id):

    with pytest.raises(DocumentPathError):

        resolve_document_path(
            document_id,
            "",
            "sample.txt",
            "local",
        )
