import logging
from pathlib import Path
from sqlalchemy.orm import Session
from app.database.models import DocumentModel
from app.services.storage_factory import (
    get_storage_provider,
)
from app.services.vector_store_factory import (
    get_vector_store_provider,
)
from app.utils.provider_config import (
    validate_application_readiness,
)
from app.utils.document_paths import (
    resolve_document_path,
)
from app.utils.cleanup_verification import (
    verify_vector_cleanup,
    verify_storage_cleanup,
    verify_legacy_file_cleanup,
)

logger = logging.getLogger(__name__)


class DocumentDeletionError(RuntimeError):
    """Document deletion failed."""

    pass


class DocumentNotFoundError(DocumentDeletionError):
    """Document does not exist."""

    pass


class DocumentBusyError(DocumentDeletionError):
    """Document is currently being processed."""

    pass


class DocumentDeletionService:

    def __init__(
        self,
        db: Session,
        storage_service=None,
        vector_store=None,
    ):

        self.db = db

        configuration = (
            validate_application_readiness()
        )

        self.mode = configuration["mode"]

        expected_dialect = (
            "sqlite"
            if self.mode == "local"
            else "postgresql"
        )

        if (
            db.get_bind().dialect.name
            != expected_dialect
        ):

            raise DocumentDeletionError(
                "Database provider mismatch."
            )

        self.storage_service = (
            storage_service
            if storage_service is not None
            else get_storage_provider()
        )

        self.vector_store = (
            vector_store
            if vector_store is not None
            else get_vector_store_provider()
        )

        if (
            self.storage_service.get_provider_name()
            != configuration["storage_provider"]
        ):

            raise DocumentDeletionError(
                "Storage provider mismatch."
            )

        if (
            self.vector_store.get_provider_name()
            != configuration["vector_store_provider"]
        ):

            raise DocumentDeletionError(
                "Vector store provider mismatch."
            )

    @staticmethod
    def delete_legacy_file(
        file_path: Path,
    ) -> None:

        # Delete only the validated document file.
        file_path.unlink(
            missing_ok=True
        )

        # Remove the directory only if it is empty.
        if file_path.parent.exists():

            try:

                file_path.parent.rmdir()

            except OSError:

                logger.warning(
                    "Legacy document directory "
                    "could not be removed."
                )

    def delete_original_file(
        self,
        path_information: dict,
    ) -> None:

        if path_information["legacy"]:

            file_path = path_information[
                "object_path"
            ]

            self.delete_legacy_file(
                file_path
            )

            verify_legacy_file_cleanup(
                file_path
            )

        else:

            object_path = path_information[
                "object_path"
            ]

            self.storage_service.delete_file(
                object_path
            )

            verify_storage_cleanup(
                storage_service=self.storage_service,
                object_path=object_path,
            )

    def delete_document(
        self,
        document_id: str,
    ) -> dict:

        document = self.db.get(
            DocumentModel,
            document_id,
        )

        if document is None:

            raise DocumentNotFoundError(
                "Document not found."
            )

        if document.status == "processing":

            raise DocumentBusyError(
                "Document is currently being processed."
            )

        if document.status not in {
            "ready",
            "error",
            "deleting",
        }:

            raise DocumentBusyError(
                "Document is not available for deletion."
            )

        # Validate ownership before deleting anything.
        path_information = resolve_document_path(
            document_id=document.id,
            file_path=document.file_path,
            file_name=document.file_name,
            mode=self.mode,
        )

        try:

            # Persist deletion state before external operations.
            document.status = "deleting"

            self.db.commit()

            # Delete only vectors belonging to this document.
            deleted_chunks = (
                self.vector_store.delete_document(
                    document_id
                )
            )

            if (
                not isinstance(deleted_chunks, int)
                or isinstance(deleted_chunks, bool)
                or deleted_chunks < 0
            ):

                raise DocumentDeletionError(
                    "Invalid vector deletion response."
                )

            # Verify that all associated vectors are gone.
            verify_vector_cleanup(
                vector_store=self.vector_store,
                document_id=document_id,
            )

            # Delete and verify the original stored file.
            self.delete_original_file(
                path_information
)

            # Delete the database record last.
            self.db.delete(document)

            self.db.commit()

            logger.info(
                "Document deleted: id=%s chunks=%s mode=%s",
                document_id,
                deleted_chunks,
                self.mode,
            )

            return {
                "message": (
                    "Document deleted successfully."
                ),
                "document_id": document_id,
                "deleted_chunks": deleted_chunks,
            }

        except Exception as error:

            self.db.rollback()

            # Keep the record in deleting status
            # so the operation can be retried.
            logger.error(
                "Document deletion failed: id=%s type=%s",
                document_id,
                type(error).__name__,
            )

            raise DocumentDeletionError(
                "Document deletion failed. "
                "Please retry deletion."
            ) from None
