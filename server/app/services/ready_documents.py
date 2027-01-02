from collections.abc import Iterable
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database.models import DocumentModel


def get_ready_document_ids(
    db: Session,
    document_ids: Iterable[str] | None = None,
) -> list[str]:

    statement = select(
        DocumentModel.id
    ).where(
        DocumentModel.status == "ready"
    )

    # Optional filtering by specific document IDs.
    if document_ids is not None:

        if isinstance(document_ids, str):

            raise ValueError(
                "document_ids must be a collection of IDs."
            )

        selected_ids = list(
            dict.fromkeys(document_ids)
        )

        # An empty selection must return no documents.
        if not selected_ids:

            return []

        statement = statement.where(
            DocumentModel.id.in_(selected_ids)
        )

    statement = statement.order_by(
        DocumentModel.id
    )

    return list(
        db.scalars(statement).all()
    )


def is_ready_document(
    db: Session,
    document_id: str,
) -> bool:

    return bool(
        get_ready_document_ids(
            db=db,
            document_ids=[document_id],
        )
    )