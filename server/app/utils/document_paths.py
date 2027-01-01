from pathlib import Path
from uuid import UUID
from app.config import settings
from app.services.storage_base import (
    validate_storage_path,
    build_storage_path,
)


class DocumentPathError(RuntimeError):
    """Invalid or unsafe document storage path."""

    pass


def validate_document_id(document_id: str) -> str:

    try:

        safe_id = str(UUID(document_id))

    except (ValueError, TypeError, AttributeError):

        raise DocumentPathError(
            "Invalid document identifier."
        ) from None

    if safe_id != document_id:

        raise DocumentPathError(
            "Invalid document identifier format."
        )

    return safe_id


def resolve_document_path(
    document_id: str,
    file_path: str,
    file_name: str,
    mode: str,
) -> dict:

    safe_id = validate_document_id(
        document_id
    )

    if not isinstance(file_path, str) or not file_path:

        raise DocumentPathError(
            "Invalid document storage path."
        )

    if mode not in {"local", "cloud"}:

        raise DocumentPathError(
            "Unsupported application mode."
        )

    # Provider-managed documents.
    if "://" in file_path:

        provider, object_path = file_path.split(
            "://", 1
        )

        expected_provider = (
            "supabase"
            if mode == "cloud"
            else "local"
        )

        if provider != expected_provider:

            raise DocumentPathError(
                "Document storage provider mismatch."
            )

        prefix = (
            settings.SUPABASE_STORAGE_PREFIX
            if provider == "supabase"
            else "documents"
        )

        try:

            safe_path = validate_storage_path(
                object_path
            )

            expected_path = build_storage_path(
                document_id=safe_id,
                file_name=file_name,
                prefix=prefix,
            )

        except Exception:

            raise DocumentPathError(
                "Invalid managed document path."
            ) from None

        if safe_path != expected_path:

            raise DocumentPathError(
                "Storage path does not belong "
                "to this document."
            )

        return {
            "provider": provider,
            "object_path": safe_path,
            "legacy": False,
        }

    # Legacy filesystem documents are local only.
    if mode != "local":

        raise DocumentPathError(
            "Legacy local paths are not "
            "supported in cloud mode."
        )

    root = Path(
        settings.UPLOAD_PATH
    ).resolve()

    extension = Path(
        file_name
    ).suffix.lower()

    if extension not in {".pdf", ".txt"}:

        raise DocumentPathError(
            "Unsupported document extension."
        )

    expected_directory = root / safe_id

    expected_file = (
        expected_directory
        / f"document{extension}"
    )

    candidate = Path(file_path)

    # Reject symbolic links in the document path.
    if (
        expected_directory.is_symlink()
        or expected_file.is_symlink()
        or candidate.is_symlink()
    ):

        raise DocumentPathError(
            "Symbolic link deletion is not allowed."
        )

    resolved_path = candidate.resolve()

    if not resolved_path.is_relative_to(root):

        raise DocumentPathError(
            "Document path escapes upload directory."
        )

    if resolved_path != expected_file:

        raise DocumentPathError(
            "Legacy path does not belong "
            "to this document."
        )

    return {
        "provider": "local",
        "object_path": resolved_path,
        "legacy": True,
    }
