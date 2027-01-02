from io import BytesIO
import pytest
from fastapi import UploadFile, HTTPException
from app.config import settings
from app.routes.upload import (
    read_upload_content,
)


def create_upload(content, filename="sample.txt"):

    return UploadFile(
        file=BytesIO(content),
        filename=filename,
    )


def test_read_valid_upload():

    file = create_upload(b"Machine learning.")

    try:

        assert read_upload_content(file) == (
            b"Machine learning."
        )

    finally:

        file.file.close()


def test_empty_upload():

    file = create_upload(b"")

    try:

        with pytest.raises(HTTPException) as error:

            read_upload_content(file)

        assert error.value.status_code == 400

    finally:

        file.file.close()


def test_upload_exact_size_limit(monkeypatch):

    monkeypatch.setattr(
        settings,
        "MAX_UPLOAD_SIZE_MB",
        1,
    )

    content = b"a" * (1024 * 1024)

    file = create_upload(content)

    try:

        assert read_upload_content(file) == content

    finally:

        file.file.close()


def test_upload_exceeds_limit(monkeypatch):

    monkeypatch.setattr(
        settings,
        "MAX_UPLOAD_SIZE_MB",
        1,
    )

    file = create_upload(
        b"a" * (1024 * 1024 + 1)
    )

    try:

        with pytest.raises(HTTPException) as error:

            read_upload_content(file)

        assert error.value.status_code == 413

    finally:

        file.file.close()


def test_multiple_upload_blocks(monkeypatch):

    monkeypatch.setattr(
        settings,
        "MAX_UPLOAD_SIZE_MB",
        3,
    )

    content = b"a" * (2 * 1024 * 1024 + 100)

    file = create_upload(content)

    try:

        assert read_upload_content(file) == content

    finally:

        file.file.close()


def test_upload_size_error_message(monkeypatch):

    monkeypatch.setattr(
        settings,
        "MAX_UPLOAD_SIZE_MB",
        1,
    )

    file = create_upload(
        b"a" * (1024 * 1024 + 1)
    )

    try:

        with pytest.raises(HTTPException) as error:

            read_upload_content(file)

        assert "1 MB" in error.value.detail

    finally:

        file.file.close()
