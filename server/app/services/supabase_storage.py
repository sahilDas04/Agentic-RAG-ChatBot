import logging
from pathlib import PurePosixPath
from supabase import create_client
from app.config import settings
from app.services.storage_base import (
    BaseStorageService,
    StorageError,
    StorageValidationError,
    validate_storage_path,
    validate_file_content,
    get_content_type,
)


logger = logging.getLogger(__name__)


class SupabaseStorageService(BaseStorageService):

    def __init__(self):

        url = settings.SUPABASE_URL.strip()

        secret = (
            settings.SUPABASE_SECRET_KEY
            .get_secret_value()
        )

        bucket_name = (
            settings.SUPABASE_BUCKET.strip()
        )

        if not url.startswith("https://"):

            raise StorageError(
                "Invalid Supabase HTTPS URL."
            )

        if not secret.strip():

            raise StorageError(
                "Supabase secret key is missing."
            )

        if not bucket_name:

            raise StorageError(
                "Supabase bucket is not configured."
            )

        self.bucket_name = bucket_name

        try:

            self.client = create_client(
                url,
                secret,
            )

            self.bucket = (
                self.client.storage
                .from_(self.bucket_name)
            )

        except Exception:

            raise StorageError(
                "Supabase storage initialization failed."
            ) from None

    def upload_file(
        self,
        object_path: str,
        content: bytes,
        content_type: str,
    ) -> str:

        safe_path = validate_storage_path(
            object_path
        )

        file_name = PurePosixPath(
            safe_path
        ).name

        validate_file_content(
            content,
            file_name,
        )

        if content_type != get_content_type(
            file_name
        ):

            raise StorageValidationError(
                "Content type does not match file type."
            )

        try:

            self.bucket.upload(
                path=safe_path,
                file=content,
                file_options={
                    "content-type": content_type,
                    "upsert": "false",
                },
            )

            return safe_path

        except Exception as error:

            logger.warning(
                "Supabase upload failed: %s",
                type(error).__name__,
            )

            raise StorageError(
                "Cloud document upload failed."
            ) from None

    def download_file(
        self,
        object_path: str,
    ) -> bytes:

        safe_path = validate_storage_path(
            object_path
        )

        try:

            content = self.bucket.download(
                safe_path
            )

            if not isinstance(content, bytes):

                raise StorageError(
                    "Unexpected storage response."
                )

            return content

        except Exception as error:

            logger.warning(
                "Supabase download failed: %s",
                type(error).__name__,
            )

            raise StorageError(
                "Cloud document download failed."
            ) from None

    def delete_file(
        self,
        object_path: str,
    ) -> None:

        safe_path = validate_storage_path(
            object_path
        )

        try:

            self.bucket.remove(
                [safe_path]
            )

        except Exception as error:

            logger.warning(
                "Supabase deletion failed: %s",
                type(error).__name__,
            )

            raise StorageError(
                "Cloud document deletion failed."
            ) from None

    def check_bucket(self) -> bool:

        try:

            bucket = (
                self.client.storage.get_bucket(
                    self.bucket_name
                )
            )

            return (
                bucket.id == self.bucket_name
                and bucket.public is False
            )

        except Exception:

            return False

    def get_provider_name(self) -> str:

        return "supabase"

    def file_exists(
        self,
        object_path: str,
    ) -> bool:

        safe_path = validate_storage_path(
            object_path
        )

        directory, _, file_name = (
            safe_path.rpartition("/")
        )

        limit = 100

        offset = 0

        try:

            while True:

                objects = self.bucket.list(
                    path=directory,
                    options={
                        "limit": limit,
                        "offset": offset,
                        "search": file_name,
                    },
                )

                if not isinstance(objects, list):

                    raise StorageError(
                        "Invalid storage listing response."
                    )

                if any(
                    item.get("name") == file_name
                    for item in objects
                ):

                    return True

                if len(objects) < limit:

                    return False

                offset += limit

        except Exception as error:

            logger.error(
                "Storage verification failed: %s",
                type(error).__name__,
            )

            raise StorageError(
                "Cloud storage verification failed."
            ) from None
