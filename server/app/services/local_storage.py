from pathlib import Path
from app.config import settings
from app.services.storage_base import (
    BaseStorageService,
    StorageError,
    StorageValidationError,
    validate_storage_path,
    validate_file_content,
    get_content_type,
)


class LocalStorageService(BaseStorageService):

    def __init__(
        self,
        root_path: str | Path | None = None,
    ):

        self.root = Path(
            root_path
            if root_path is not None
            else settings.UPLOAD_PATH
        ).resolve()

        self.root.mkdir(
            parents=True,
            exist_ok=True,
        )

    def _resolve_path(
        self,
        object_path: str,
    ) -> Path:

        safe_path = validate_storage_path(
            object_path
        )

        target = (
            self.root / safe_path
        ).resolve()

        if not target.is_relative_to(self.root):

            raise StorageValidationError(
                "Storage path escapes upload directory."
            )

        return target

    def upload_file(
        self,
        object_path: str,
        content: bytes,
        content_type: str,
    ) -> str:

        target = self._resolve_path(object_path)

        validate_file_content(
            content,
            target.name,
        )

        if content_type != get_content_type(
            target.name
        ):

            raise StorageValidationError(
                "Content type does not match file type."
            )

        try:

            target.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            with target.open("xb") as file:

                try:

                    file.write(content)

                except Exception:

                    file.close()

                    target.unlink(
                        missing_ok=True
                    )

                    raise

            return object_path

        except FileExistsError:

            raise StorageError(
                "Storage object already exists."
            ) from None

        except OSError:

            raise StorageError(
                "Local file upload failed."
            ) from None

    def download_file(
        self,
        object_path: str,
    ) -> bytes:

        target = self._resolve_path(object_path)

        try:

            return target.read_bytes()

        except OSError:

            raise StorageError(
                "Local file download failed."
            ) from None

    def delete_file(
        self,
        object_path: str,
    ) -> None:

        target = self._resolve_path(object_path)

        try:

            target.unlink(
                missing_ok=True
            )

        except OSError:

            raise StorageError(
                "Local file deletion failed."
            ) from None

    def get_provider_name(self) -> str:

        return "local"

    def file_exists(
        self,
        object_path: str,
    ) -> bool:

        target = self._resolve_path(
            object_path
        )

        try:

            target.stat()

            return True

        except FileNotFoundError:

            return False

        except OSError:

            raise StorageError(
                "Local storage verification failed."
            ) from None
