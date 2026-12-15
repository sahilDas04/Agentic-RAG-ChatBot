import logging
import shutil
from pathlib import Path
from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.database.models import DocumentModel
from app.schemas.documents import (
    DocumentResponse,
    DocumentDeleteResponse
)
from app.services.vector_store import (
    get_vector_store_service
)


router = APIRouter(prefix="/api/documents", tags=["Documents"])

logger = logging.getLogger(__name__)


# Get all documents
@router.get("", response_model=list[DocumentResponse])
def get_documents(db: Session = Depends(get_db)):

    statement = select(
        DocumentModel
    ).order_by(
        DocumentModel.created_at.desc()
    )

    return db.scalars(statement).all()


# Get single document
@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(document_id: str, db: Session = Depends(get_db)):

    document = db.get(
        DocumentModel,
        document_id
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return document


# Delete document
@router.delete("/{document_id}", response_model=DocumentDeleteResponse)
def delete_document(document_id: str, db: Session = Depends(get_db)):

    document = db.get(
        DocumentModel,
        document_id
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    try:

        # Mark document as unavailable
        document.status = "deleting"

        db.commit()

        # Delete vectors
        vector_store = get_vector_store_service()

        deleted_chunks = vector_store.delete_document(
            document_id
        )

        # Delete uploaded document directory
        file_directory = Path(
            document.file_path
        ).parent

        if file_directory.exists():

            shutil.rmtree(file_directory)

        # Delete SQLite record
        db.delete(document)

        db.commit()

        return {
            "message": "Document deleted successfully.",
            "document_id": document_id,
            "deleted_chunks": deleted_chunks
        }

    except Exception as error:

        db.rollback()

        logger.exception(
            "Document deletion failed: %s",
            document_id
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Document deletion failed. "
                "Please retry deletion."
            )
        ) from error