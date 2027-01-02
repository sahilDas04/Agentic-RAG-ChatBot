import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from sqlalchemy.orm import Session
from langchain_core.documents import Document
from app.config import settings
from app.database.models import DocumentModel
from app.services.document_loader import DocumentLoader
from app.services.text_splitter import TextSplitter
from app.services.storage_base import (
    validate_file_name,
    validate_file_content,
    get_content_type,
    build_storage_path,
)
from app.services.storage_factory import (
    get_storage_provider,
)
from app.services.vector_store_factory import (
    get_vector_store_provider,
)
from app.utils.provider_config import (
    validate_application_readiness,
)
from app.utils.cleanup_verification import (
    verify_vector_cleanup,
    verify_storage_cleanup,
)

logger = logging.getLogger(__name__)


class DocumentProcessingError(RuntimeError):
    """Document processing failed."""

    pass


class DocumentExtractionError(DocumentProcessingError):
    """Document text extraction failed."""

    pass


class DocumentProcessor:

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

            raise DocumentProcessingError(
                "Database session does not match "
                "the active provider configuration."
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

            raise DocumentProcessingError(
                "Storage provider mismatch."
            )

        if (
            self.vector_store.get_provider_name()
            != configuration["vector_store_provider"]
        ):

            raise DocumentProcessingError(
                "Vector store provider mismatch."
            )

    @staticmethod
    def extract_documents(
        content: bytes,
        file_name: str,
    ) -> list[Document]:

        safe_name = validate_file_name(file_name)

        validate_file_content(
            content,
            safe_name,
        )

        extension = Path(safe_name).suffix.lower()

        try:

            with TemporaryDirectory(
                prefix="agentic-rag-"
            ) as directory:

                temporary_path = (
                    Path(directory)
                    / f"document{extension}"
                )

                temporary_path.write_bytes(content)

                documents = DocumentLoader.load_document(
                    temporary_path
                )

                for document in documents:

                    document.metadata["source"] = (
                        safe_name
                    )

                if not documents:

                    raise DocumentExtractionError(
                        "No readable text found."
                    )

                return documents

        except Exception as error:

            logger.warning(
                "Document extraction failed: %s",
                type(error).__name__,
            )

            raise DocumentExtractionError(
                "Document could not be read or "
                "contains no readable text."
            ) from None

    @staticmethod
    def create_chunks(
        documents: list[Document],
        document_id: str,
    ) -> list[Document]:

        splitter = TextSplitter()

        chunks = splitter.split_document(
            documents=documents,
            document_id=document_id,
        )

        if not chunks:

            raise DocumentProcessingError(
                "No valid document chunks generated."
            )

        return chunks

    def process_document(
        self,
        content: bytes,
        file_name: str,
    ) -> DocumentModel:

        safe_name = validate_file_name(file_name)

        validate_file_content(
            content,
            safe_name,
        )

        document_id = str(uuid4())

        extension = Path(safe_name).suffix.lower()

        content_type = get_content_type(
            safe_name
        )

        # Extract before creating persistent resources.
        documents = self.extract_documents(
            content,
            safe_name,
        )

        chunks = self.create_chunks(
            documents,
            document_id,
        )

        prefix = (
            settings.SUPABASE_STORAGE_PREFIX
            if self.mode == "cloud"
            else "documents"
        )

        object_path = build_storage_path(
            document_id=document_id,
            file_name=safe_name,
            prefix=prefix,
        )

        # Explicitly identify new provider-managed paths.
        # Existing local file paths remain unchanged.
        file_path = (
            f"{self.storage_service.get_provider_name()}"
            f"://{object_path}"
        )

        record_created = False

        storage_attempted = False

        indexing_attempted = False

        try:

            document_record = DocumentModel(
                id=document_id,
                file_name=safe_name,
                file_path=file_path,
                file_type=extension.lstrip("."),
                file_size=len(content),
                total_chunks=0,
                status="processing",
            )

            # pgvector requires a committed parent record.
            self.db.add(document_record)

            self.db.commit()

            record_created = True

            # Persist the original document.
            storage_attempted = True

            stored_path = self.storage_service.upload_file(
                object_path=object_path,
                content=content,
                content_type=content_type,
            )

            if stored_path != object_path:

                raise DocumentProcessingError(
                    "Unexpected storage object path."
                )

            # Generate embeddings and index chunks.
            indexing_attempted = True

            stored_ids = self.vector_store.add_documents(
                documents=chunks,
                document_id=document_id,
            )

            if (
                len(stored_ids) != len(chunks)
                or len(set(stored_ids)) != len(chunks)
            ):

                raise DocumentProcessingError(
                    "Indexed chunk count does not match."
                )

            document_record.total_chunks = len(chunks)

            document_record.status = "ready"

            self.db.commit()

            logger.info(
                "Document processed: id=%s chunks=%s mode=%s",
                document_id,
                len(chunks),
                self.mode,
            )

            return document_record

        except Exception as error:

            self.db.rollback()
            try:

                existing_record = self.db.get(
                    DocumentModel,
                    document_id,
                )

            except Exception:

                self.db.rollback()

                logger.error(
                    "Document state could not be verified: id=%s",
                    document_id,
                )

                raise DocumentProcessingError(
                    "Document state could not be verified. "
                    "Maintenance recovery may be required."
                ) from None

            # Do not destroy a successfully committed document.
            if (
                existing_record is not None
                and existing_record.status == "ready"
            ):

                return existing_record

            self._cleanup_failed_document(
                document_id=document_id,
                object_path=object_path,
                record_created=(
                    existing_record is not None
                ),
                storage_attempted=storage_attempted,
                indexing_attempted=indexing_attempted,
            )

            logger.error(
                "Document processing failed: id=%s type=%s",
                document_id,
                type(error).__name__,
            )

            raise DocumentProcessingError(
                "Document processing failed."
            ) from None

    def _cleanup_failed_document(
        self,
        document_id: str,
        object_path: str,
        record_created: bool,
        storage_attempted: bool,
        indexing_attempted: bool,
    ) -> None:

        cleanup_failed = False

        if indexing_attempted:

            try:

                self.vector_store.delete_document(
                    document_id
                )

                verify_vector_cleanup(
                    vector_store=self.vector_store,
                    document_id=document_id,
                )

            except Exception:

                cleanup_failed = True

                logger.error(
                    "Vector cleanup failed: id=%s",
                    document_id,
                )

        if storage_attempted:

            try:

                self.storage_service.delete_file(
                    object_path
                )

                verify_storage_cleanup(
                    storage_service=self.storage_service,
                    object_path=object_path,
                )

            except Exception:

                cleanup_failed = True

                logger.error(
                    "Storage cleanup failed: id=%s",
                    document_id,
                )

        if record_created:

            try:

                record = self.db.get(
                    DocumentModel,
                    document_id,
                )

                if record is not None:

                    if cleanup_failed:

                        record.status = "error"

                    else:

                        self.db.delete(record)

                    self.db.commit()

            except Exception:

                self.db.rollback()

                logger.error(
                    "Database cleanup failed: id=%s",
                    document_id,
                )