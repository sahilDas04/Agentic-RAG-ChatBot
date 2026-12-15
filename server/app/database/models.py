from uuid import uuid4
from datetime import datetime, timezone
from sqlalchemy import (
    String,
    Integer,
    Float,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    JSON
)
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)
from app.database.database import Base


def generate_id():

    return str(uuid4())


def utc_now():

    return datetime.now(timezone.utc)


# Document Model

class DocumentModel(Base):

    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_id
    )

    file_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    file_path: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    file_type: Mapped[str] = mapped_column(
        String(10),
        nullable=False
    )

    file_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    total_chunks: Mapped[int] = mapped_column(
        Integer,
        default=0
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="ready"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now
    )


# Chat Session Model

class ChatSession(Base):

    __tablename__ = "chat_sessions"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_id
    )

    title: Mapped[str] = mapped_column(
        String(255),
        default="New Chat"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )

    messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        passive_deletes=True
    )


# Chat Message Model

class ChatMessage(Base):

    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    session_id: Mapped[str] = mapped_column(
        ForeignKey(
            "chat_sessions.id",
            ondelete="CASCADE"
        ),
        index=True,
        nullable=False
    )

    document_id: Mapped[str | None] = mapped_column(
        ForeignKey(
            "documents.id",
            ondelete="SET NULL"
        ),
        nullable=True
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    sources: Mapped[list] = mapped_column(
        JSON,
        default=list
    )

    execution_trace: Mapped[list] = mapped_column(
        JSON,
        default=list
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="success"
    )

    grounded: Mapped[bool] = mapped_column(
        Boolean,
        default=False
    )

    final_query: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    retrieval_retries: Mapped[int] = mapped_column(
        Integer,
        default=0
    )

    generation_retries: Mapped[int] = mapped_column(
        Integer,
        default=0
    )

    execution_time_ms: Mapped[float] = mapped_column(
        Float,
        default=0.0
    )

    error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now
    )

    session: Mapped["ChatSession"] = relationship(
        back_populates="messages"
    )