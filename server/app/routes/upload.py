import logging
import shutil
from uuid import uuid4
from pathlib import Path
from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Depends,
    HTTPException
)
from sqlalchemy.orm import Session
from app.config import settings
from app.database.database import get_db
from app.database.models import DocumentModel
from app.schemas.documents import UploadResponse
from app.services.document_loader import DocumentLoader
from app.services.text_splitter import TextSplitter
from app.services.vector_store import get_vector_store_service


router = APIRouter(prefix="/api", tags=["Upload"])

logger = logging.getLogger(__name__)


@router.post("/upload", response_model=UploadResponse, status_code=201)
def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):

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
                        )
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
                detail="Document could not be read or contains no readable text."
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