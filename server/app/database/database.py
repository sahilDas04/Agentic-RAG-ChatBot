from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import (
    DeclarativeBase,
    sessionmaker,
    Session
)

from app.config import settings


Path("storage").mkdir(
    parents=True,
    exist_ok=True
)


# Database engine
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={
        "check_same_thread": False
    }
)


# Enable SQLite foreign keys
@event.listens_for(engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):

    cursor = dbapi_connection.cursor()

    cursor.execute("PRAGMA foreign_keys=ON")

    cursor.close()


# Session factory
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False
)


# Base model
class Base(DeclarativeBase):
    pass


# FastAPI database dependency
def get_db():

    db: Session = SessionLocal()

    try:

        yield db

    finally:

        db.close()


# Initialize database
def init_db():

    from app.database import models

    Base.metadata.create_all(
        bind=engine
    )