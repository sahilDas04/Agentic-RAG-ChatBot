from sqlalchemy import text
from sqlalchemy.orm import (
    DeclarativeBase,
    sessionmaker,
    Session,
)
from app.database.engine_factory import (
    create_database_engine,
    get_database_provider,
)

# Active database engine
engine = create_database_engine()


# Session factory
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


# Base model
class Base(DeclarativeBase):
    pass


# FastAPI database dependency
def get_db():

    db: Session = SessionLocal()

    try:
        yield db

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# Database connection health check
def check_database_connection() -> bool:

    try:
        with engine.connect() as connection:

            result = connection.execute(
                text("SELECT 1")
            ).scalar_one()

            return result == 1

    except Exception:
        return False


# Database provider information
def get_database_info() -> dict:

    return {
        "provider": get_database_provider(),
        "dialect": engine.dialect.name,
        "driver": engine.dialect.driver,
        "connected": check_database_connection(),
    }


# Initialize database
def init_db():

    from app.database.schema_manager import (
        initialize_sqlite_schema,
        get_schema_information,
    )

    if engine.dialect.name == "sqlite":

        initialize_sqlite_schema(engine)

    else:

        if not check_database_connection():

            raise RuntimeError(
                "PostgreSQL connection failed."
            )

        information = get_schema_information(engine)

        if not information["schema_ready"]:

            raise RuntimeError(
                "PostgreSQL schema is not initialized. "
                "Run the cloud database setup script."
            )

# Release database connections
def dispose_database() -> None:

    engine.dispose()
