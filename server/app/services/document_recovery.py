import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.config import settings
from app.database.models import DocumentModel
from app.services.document_deletion import (
    DocumentDeletionService,
)
from app.utils.document_paths import (
    resolve_document_path,
)
from app.utils.provider_config import (
    validate_application_readiness,
)

logger = logging.getLogger(__name__)


RECOVERABLE_STATUSES = (
    "processing",
    "error",
    "deleting",
)


class DocumentRecoveryError(RuntimeError):
    """Document recovery failed."""

    pass


class DocumentRecoveryService:

    def __init__(
        self,
        db: Session,
        deletion_service=None,
    ):

        self.db = db

        self.deletion_service = deletion_service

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

            raise DocumentRecoveryError(
                "Database provider mismatch."
            )

        self.min_age_minutes = (
            settings.DOCUMENT_RECOVERY_MIN_AGE_MINUTES
        )

        self.batch_size = (
            settings.DOCUMENT_RECOVERY_BATCH_SIZE
        )

        if self.min_age_minutes < 1:

            raise DocumentRecoveryError(
                "Recovery minimum age must be positive."
            )

        if self.batch_size < 1:

            raise DocumentRecoveryError(
                "Recovery batch size must be positive."
            )

    @staticmethod
    def normalize_datetime(value):

        if value.tzinfo is None:

            return value.replace(
                tzinfo=timezone.utc
            )

        return value.astimezone(
            timezone.utc
        )

    def get_cutoff(self):

        return (
            datetime.now(timezone.utc)
            - timedelta(
                minutes=self.min_age_minutes
            )
        )

    def find_candidates(self) -> list[dict]:

        cutoff = self.get_cutoff()

        statement = (
            select(DocumentModel)
            .where(
                DocumentModel.status.in_(
                    RECOVERABLE_STATUSES
                ),
                DocumentModel.created_at <= cutoff,
            )
            .order_by(
                DocumentModel.created_at.asc(),
                DocumentModel.id.asc(),
            )
            .limit(self.batch_size)
        )

        documents = self.db.scalars(
            statement
        ).all()

        candidates = []

        for document in documents:

            created_at = self.normalize_datetime(
                document.created_at
            )

            candidates.append({
                "document_id": document.id,
                "file_name": document.file_name,
                "status": document.status,
                "created_at": created_at.isoformat(),
            })

        return candidates

    def recover_document(
        self,
        document_id: str,
        maintenance_confirmed: bool = False,
    ) -> dict:

        if not maintenance_confirmed:

            raise DocumentRecoveryError(
                "Offline maintenance confirmation "
                "is required."
            )

        self.db.expire_all()

        document = self.db.get(
            DocumentModel,
            document_id,
        )

        if document is None:

            return {
                "document_id": document_id,
                "status": "already_removed",
            }

        if document.status not in (
            RECOVERABLE_STATUSES
        ):

            return {
                "document_id": document_id,
                "status": "skipped",
                "reason": "Document is not recoverable.",
            }

        created_at = self.normalize_datetime(
            document.created_at
        )

        if created_at > self.get_cutoff():

            return {
                "document_id": document_id,
                "status": "skipped",
                "reason": "Document is too recent.",
            }

        # Validate path ownership before changing state.
        resolve_document_path(
            document_id=document.id,
            file_path=document.file_path,
            file_name=document.file_name,
            mode=self.mode,
        )

        try:

            if self.deletion_service is None:

                self.deletion_service = (
                    DocumentDeletionService(
                        db=self.db
                    )
                )

            # Interrupted uploads must become
            # eligible for deletion.
            if document.status == "processing":

                document.status = "error"

                self.db.commit()

            result = (
                self.deletion_service.delete_document(
                    document_id=document_id,
                )
            )

            return {
                "document_id": document_id,
                "status": "recovered",
                "deleted_chunks": (
                    result["deleted_chunks"]
                ),
            }

        except Exception as error:

            self.db.rollback()

            logger.error(
                "Document recovery failed: id=%s type=%s",
                document_id,
                type(error).__name__,
            )

            raise DocumentRecoveryError(
                "Document recovery failed."
            ) from None

    def run(
        self,
        dry_run: bool = True,
        maintenance_confirmed: bool = False,
    ) -> dict:

        if (
            not dry_run
            and not maintenance_confirmed
        ):

            raise DocumentRecoveryError(
                "Stop all application workers "
                "before applying recovery."
            )

        candidates = self.find_candidates()

        report = {
            "mode": self.mode,
            "dry_run": dry_run,
            "candidates": len(candidates),
            "recovered": 0,
            "failed": 0,
            "skipped": 0,
            "results": [],
        }

        if dry_run:

            report["results"] = candidates

            return report

        for candidate in candidates:

            document_id = candidate[
                "document_id"
            ]

            try:

                result = self.recover_document(
                    document_id=document_id,
                    maintenance_confirmed=True,
                )

                report["results"].append(
                    result
                )

                if result["status"] == "recovered":

                    report["recovered"] += 1

                else:

                    report["skipped"] += 1

            except Exception as error:

                self.db.rollback()

                logger.error(
                    "Recovery candidate failed: "
                    "id=%s type=%s",
                    document_id,
                    type(error).__name__,
                )

                report["failed"] += 1

                report["results"].append({
                    "document_id": document_id,
                    "status": "failed",
                    "reason": (
                        "Recovery could not be completed."
                    ),
                })

        return report
