import logging
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.database.models import DocumentModel
from app.schemas.documents import (
    DocumentResponse,
    DocumentDeleteResponse,
)
from app.services.document_deletion import (
    DocumentDeletionService,
    DocumentDeletionError,
    DocumentNotFoundError,
    DocumentBusyError,
)
from app.utils.document_paths import (
    DocumentPathError,
)
from app.utils.provider_config import (
    ProviderConfigurationError,
)

router = APIRouter(
    prefix="/api/documents",
    tags=["Documents"],
)

logger = logging.getLogger(__name__)


# Get all documents
@router.get(
    "",
    response_model=list[DocumentResponse],
)
def get_documents(
    db: Session = Depends(get_db),
):

    statement = select(
        DocumentModel
    ).order_by(
        DocumentModel.created_at.desc()
    )

    return db.scalars(statement).all()


# Get single document
@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
)
def get_document(
    document_id: str,
    db: Session = Depends(get_db),
):

    document = db.get(
        DocumentModel,
        document_id,
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    return document


# Delete document
@router.delete(
    "/{document_id}",
    response_model=DocumentDeleteResponse,
)
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
):

    # Check existence before initializing providers.
    document = db.get(
        DocumentModel,
        document_id,
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    try:

        service = DocumentDeletionService(
            db=db
        )

        return service.delete_document(
            document_id=document_id,
        )

    except DocumentNotFoundError:

        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        ) from None

    except DocumentBusyError:

        raise HTTPException(
            status_code=409,
            detail=(
                "Document is currently unavailable "
                "for deletion."
            ),
        ) from None

    except ProviderConfigurationError:

        raise HTTPException(
            status_code=503,
            detail=(
                "Document deletion service "
                "is unavailable."
            ),
        ) from None

    except DocumentPathError:

        logger.error(
            "Unsafe document path rejected: id=%s",
            document_id,
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Document storage path could "
                "not be validated."
            ),
        ) from None

    except DocumentDeletionError:

        raise HTTPException(
            status_code=500,
            detail=(
                "Document deletion failed. "
                "Please retry deletion."
            ),
        ) from None

    except Exception as error:

        db.rollback()

        logger.error(
            "Unexpected deletion failure: id=%s type=%s",
            document_id,
            type(error).__name__,
        )

        raise HTTPException(
            status_code=500,
            detail="Document deletion failed.",
        ) from None
