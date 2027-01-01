from uuid import uuid4
import pytest
from app.config import settings
from app.services.storage_base import (
    StorageValidationError,
    get_content_type,
    validate_file_name,
    validate_file_content,
    validate_storage_path,
    build_storage_path,
)


def test_pdf_content_type():

    assert get_content_type(
        "sample.pdf"
    ) == "application/pdf"


def test_txt_content_type():

    assert get_content_type(
        "sample.TXT"
    ) == "text/plain"


def test_unsupported_file_type():

    with pytest.raises(StorageValidationError):

        get_content_type("sample.exe")


def test_valid_file_name():

    assert validate_file_name(
        "Machine Learning.pdf"
    ) == "Machine Learning.pdf"


@pytest.mark.parametrize(
    "name",
    [
        "../sample.pdf",
        "folder/sample.txt",
        "folder\\sample.txt",
        "",
        "C:sample.pdf",
    ],
)
def test_unsafe_file_name(name):

    with pytest.raises(StorageValidationError):

        validate_file_name(name)


def test_valid_pdf_signature():

    validate_file_content(
        b"%PDF-1.7\nTest",
        "sample.pdf",
    )


def test_invalid_pdf_signature():

    with pytest.raises(StorageValidationError):

        validate_file_content(
            b"Not a PDF",
            "sample.pdf",
        )


def test_valid_text_content():

    validate_file_content(
        b"Agentic RAG storage test.",
        "sample.txt",
    )


def test_empty_file():

    with pytest.raises(StorageValidationError):

        validate_file_content(
            b"",
            "sample.txt",
        )


def test_file_size_limit(monkeypatch):

    monkeypatch.setattr(
        settings,
        "MAX_UPLOAD_SIZE_MB",
        1,
    )

    with pytest.raises(StorageValidationError):

        validate_file_content(
            b"a" * (1024 * 1024 + 1),
            "sample.txt",
        )


def test_invalid_text_encoding():

    with pytest.raises(StorageValidationError):

        validate_file_content(
            b"\xff\xfe",
            "sample.txt",
        )


def test_valid_storage_path():

    path = "uploads/document/original.pdf"

    assert validate_storage_path(path) == path


@pytest.mark.parametrize(
    "path",
    [
        "../original.pdf",
        "/uploads/original.pdf",
        "uploads/../original.pdf",
        "uploads\\original.pdf",
        "uploads//original.pdf",
    ],
)
def test_unsafe_storage_path(path):

    with pytest.raises(StorageValidationError):

        validate_storage_path(path)


def test_uuid_storage_path():

    document_id = str(uuid4())

    path = build_storage_path(
        document_id,
        "Machine Learning.PDF",
    )

    assert path == (
        f"uploads/{document_id}/original.pdf"
    )


def test_invalid_document_id():

    with pytest.raises(StorageValidationError):

        build_storage_path(
            "invalid-id",
            "sample.txt",
        )
