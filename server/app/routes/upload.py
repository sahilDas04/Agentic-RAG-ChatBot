import logging
import shutil
from uuid import uuid4
from pathlib import Path
from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Depends,
    HTTPException,
)
from sqlalchemy.orm import Session
from app.config import settings
from app.database.database import get_db
from app.database.models import DocumentModel
from app.schemas.documents import UploadResponse
from app.services.document_loader import DocumentLoader
from app.services.text_splitter import TextSplitter
from app.services.document_processor import (
    DocumentProcessor,
    DocumentProcessingError,
    DocumentExtractionError,
)
from app.services.storage_base import (
    StorageValidationError,
    validate_file_name,
    validate_file_content,
)
from app.utils.provider_config import (
    ProviderConfigurationError,
    validate_provider_configuration,
)


router = APIRouter(prefix="/api", tags=["Upload"])

logger = logging.getLogger(__name__)


# Bounded Upload Reading
def read_upload_content(
    file: UploadFile,
) -> bytes:

    max_size = (
        settings.MAX_UPLOAD_SIZE_MB
        * 1024
        * 1024
    )

    block_size = 1024 * 1024

    content = bytearray()

    while True:

        remaining = max_size - len(content)

        block = file.file.read(
            min(block_size, remaining + 1)
        )

        if not block:
            break

        if len(content) + len(block) > max_size:

            raise HTTPException(
                status_code=413,
                detail=(
                    f"Maximum file size is "
                    f"{settings.MAX_UPLOAD_SIZE_MB} MB."
                ),
            )

        content.extend(block)

    if not content:

        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    return bytes(content)


# Legacy Upload Pipeline
def legacy_upload_document(
    file: UploadFile,
    db: Session,
):

    from app.services.vector_store import (
        get_vector_store_service,
    )

    document_id = str(uuid4())

    # Sanitize filename
    file_name = (
        (file.filename or "")
        .replace("\\", "/")
        .split("/")[-1]
    )

    extension = Path(file_name).suffix.lower()

    if extension not in DocumentLoader.SUPPORTED_EXTENSIONS:

        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are supported."
        )

    if len(file_name) > 255:

        raise HTTPException(
            status_code=400,
            detail="Filename is too long."
        )

    max_size = (
        settings.MAX_UPLOAD_SIZE_MB
        * 1024
        * 1024
    )

    upload_dir = (
        Path(settings.UPLOAD_PATH)
        / document_id
    )

    # Store with a safe internal filename
    file_path = upload_dir / f"document{extension}"

    vector_store = None
    file_size = 0

    try:

        upload_dir.mkdir(
            parents=True,
            exist_ok=False
        )

        # Save file in blocks
        with file_path.open("wb") as destination:

            while block := file.file.read(1024 * 1024):

                file_size += len(block)

                if file_size > max_size:

                    raise HTTPException(
                        status_code=413,
                        detail=(
                            f"Maximum file size is "
                            f"{settings.MAX_UPLOAD_SIZE_MB} MB."
                        ),
                    )

                destination.write(block)

        if file_size == 0:

            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty."
            )

        # Extract document text
        try:

            documents = DocumentLoader.load_document(
                file_path
            )

        except Exception as error:

            raise HTTPException(
                status_code=422,
                detail=(
                    "Document could not be read or "
                    "contains no readable text."
                ),
            ) from error

        # Preserve original filename for citations
        for document in documents:

            document.metadata["source"] = file_name

        # Split document
        splitter = TextSplitter()

        chunks = splitter.split_document(
            documents=documents,
            document_id=document_id
        )

        # Store embeddings
        vector_store = get_vector_store_service()

        vector_store.add_documents(chunks)

        # Save document metadata
        document_record = DocumentModel(
            id=document_id,
            file_name=file_name,
            file_path=str(file_path),
            file_type=extension.lstrip("."),
            file_size=file_size,
            total_chunks=len(chunks),
            status="ready"
        )

        db.add(document_record)

        db.commit()

        return {
            "message": "Document uploaded successfully.",
            "document": document_record
        }

    except Exception as error:

        db.rollback()

        # Attempt to remove partially indexed vectors
        if vector_store is not None:

            try:

                vector_store.delete_document(
                    document_id
                )

            except Exception:

                logger.exception(
                    "Vector cleanup failed for %s",
                    document_id
                )

        # Remove partially uploaded files
        shutil.rmtree(
            upload_dir,
            ignore_errors=True
        )

        if isinstance(error, HTTPException):

            raise

        logger.exception("Document upload failed")

        raise HTTPException(
            status_code=500,
            detail="Document processing failed."
        ) from error

    finally:

        file.file.close()


# Provider-Independent Upload Pipeline
def process_uploaded_document(
    file: UploadFile,
    db: Session,
):

    try:

        # Preserve the original filename while
        # removing any client-supplied directory.
        file_name = (
            (file.filename or "")
            .replace("\\", "/")
            .split("/")[-1]
        )

        file_name = validate_file_name(
            file_name
        )

        content = read_upload_content(file)

        validate_file_content(
            content,
            file_name,
        )

        processor = DocumentProcessor(
            db=db
        )

        document_record = (
            processor.process_document(
                content=content,
                file_name=file_name,
            )
        )

        return {
            "message": (
                "Document uploaded successfully."
            ),
            "document": document_record,
        }

    except HTTPException:

        raise

    except StorageValidationError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from None

    except DocumentExtractionError:

        raise HTTPException(
            status_code=422,
            detail=(
                "Document could not be read or "
                "contains no readable text."
            ),
        ) from None

    except ProviderConfigurationError:

        logger.error(
            "Invalid document provider configuration."
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Document processing service "
                "is unavailable."
            ),
        ) from None

    except DocumentProcessingError:

        logger.error(
            "Document processing failed."
        )

        raise HTTPException(
            status_code=500,
            detail="Document processing failed.",
        ) from None

    except Exception as error:

        db.rollback()

        logger.error(
            "Unexpected upload failure: %s",
            type(error).__name__,
        )

        raise HTTPException(
            status_code=500,
            detail="Document processing failed.",
        ) from None

    finally:

        file.file.close()


# Unified Upload Endpoint
@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=201,
)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):

    try:

        mode = validate_provider_configuration()

        if not settings.DOCUMENT_PROCESSOR_ENABLED:

            if mode != "local":

                raise HTTPException(
                    status_code=503,
                    detail=(
                        "Cloud document processing "
                        "is not enabled."
                    ),
                )

            return legacy_upload_document(
                file=file,
                db=db,
            )

        return process_uploaded_document(
            file=file,
            db=db,
        )

    except ProviderConfigurationError:

        raise HTTPException(
            status_code=503,
            detail=(
                "Document processing service "
                "is unavailable."
            ),
        ) from None

    finally:

        if not file.file.closed:

            file.file.close()
