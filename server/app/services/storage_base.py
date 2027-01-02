from abc import ABC, abstractmethod
from pathlib import PurePosixPath
from uuid import UUID
import re
from app.config import settings


ALLOWED_FILE_TYPES = {
    ".pdf": "application/pdf",
    ".txt": "text/plain",
}


class StorageError(RuntimeError):
    """Base document storage error."""

    pass


class StorageValidationError(StorageError):
    """Invalid document or storage path."""

    pass


def get_content_type(file_name: str) -> str:

    extension = PurePosixPath(
        file_name
    ).suffix.lower()

    if extension not in ALLOWED_FILE_TYPES:

        raise StorageValidationError(
            "Only PDF and TXT files are supported."
        )

    return ALLOWED_FILE_TYPES[extension]


def validate_file_name(file_name: str) -> str:

    if not isinstance(file_name, str):

        raise StorageValidationError(
            "Invalid file name."
        )

    name = file_name.strip()

    if (
        not name
        or name in {".", ".."}
        or "/" in name
        or "\\" in name
        or ":" in name
        or len(name) > 255
        or any(ord(char) < 32 for char in name)
    ):

        raise StorageValidationError(
            "Invalid file name."
        )

    get_content_type(name)

    return name


def validate_file_content(
    content: bytes,
    file_name: str,
) -> None:

    name = validate_file_name(file_name)

    if not isinstance(content, bytes):

        raise StorageValidationError(
            "File content must be bytes."
        )

    if not content:

        raise StorageValidationError(
            "Uploaded file is empty."
        )

    max_size = (
        settings.MAX_UPLOAD_SIZE_MB
        * 1024
        * 1024
    )

    if len(content) > max_size:

        raise StorageValidationError(
            "File exceeds the maximum upload size."
        )

    extension = PurePosixPath(name).suffix.lower()

    if extension == ".pdf":

        if not content.startswith(b"%PDF-"):

            raise StorageValidationError(
                "Invalid PDF file signature."
            )

    elif extension == ".txt":

        try:

            decoded = content.decode("utf-8-sig")

        except UnicodeDecodeError:

            raise StorageValidationError(
                "TXT files must use UTF-8 encoding."
            ) from None

        if "\x00" in decoded or not decoded.strip():

            raise StorageValidationError(
                "Invalid or empty text file."
            )


def validate_storage_path(object_path: str) -> str:

    if not isinstance(object_path, str):

        raise StorageValidationError(
            "Invalid storage object path."
        )

    if (
        not object_path
        or "\\" in object_path
        or len(object_path) > 512
    ):

        raise StorageValidationError(
            "Invalid storage object path."
        )

    parts = object_path.split("/")

    if any(
        not part
        or part in {".", ".."}
        or not re.fullmatch(
            r"[A-Za-z0-9_.-]+",
            part,
        )
        for part in parts
    ):

        raise StorageValidationError(
            "Unsafe storage object path."
        )

    return object_path


def build_storage_path(
    document_id: str,
    file_name: str,
    prefix: str = "uploads",
) -> str:

    name = validate_file_name(file_name)

    try:

        safe_id = str(UUID(document_id))

    except (ValueError, TypeError, AttributeError):

        raise StorageValidationError(
            "Invalid document identifier."
        ) from None

    extension = PurePosixPath(name).suffix.lower()

    path = (
        f"{prefix}/{safe_id}/original{extension}"
    )

    return validate_storage_path(path)


class BaseStorageService(ABC):

    @abstractmethod
    def upload_file(
        self,
        object_path: str,
        content: bytes,
        content_type: str,
    ) -> str:

        raise NotImplementedError

    @abstractmethod
    def download_file(
        self,
        object_path: str,
    ) -> bytes:

        raise NotImplementedError

    @abstractmethod
    def delete_file(
        self,
        object_path: str,
    ) -> None:

        raise NotImplementedError

    @abstractmethod
    def get_provider_name(self) -> str:

        raise NotImplementedError

    @abstractmethod
    def file_exists(
        self,
        object_path: str,
    ) -> bool:

        raise NotImplementedError
