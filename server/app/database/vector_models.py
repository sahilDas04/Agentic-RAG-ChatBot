from datetime import datetime
from sqlalchemy import (
    String,
    Integer,
    Text,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)
from pgvector.sqlalchemy import Vector
from app.database.database import Base
from app.database.models import (
    generate_id,
    utc_now,
)

class SupabaseVector(Vector):
    """Schema-qualified Supabase pgvector type."""

    cache_ok = True

    def get_col_spec(self, **kw):
        if self.dim is None:
            return "extensions.vector"

        return f"extensions.vector({self.dim})"


class DocumentChunk(Base):
    """Permanent PostgreSQL document chunk model."""

    __tablename__ = "document_chunks"

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "chunk_index",
            name="uq_document_chunks_document_index",
        ),

        CheckConstraint(
            "chunk_index >= 0",
            name="ck_document_chunks_index_positive",
        ),

        CheckConstraint(
            "length(trim(content)) > 0",
            name="ck_document_chunks_content_not_empty",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_id,
    )

    document_id: Mapped[str] = mapped_column(
        String(36),

        ForeignKey(
            "documents.id",
            ondelete="CASCADE",
        ),

        nullable=False,
    )

    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    chunk_metadata: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )

    embedding: Mapped[list[float]] = mapped_column(
        SupabaseVector(768),
        nullable=False,
    )

    embedding_model: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="gemini-embedding-001",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
