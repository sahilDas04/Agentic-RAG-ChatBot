from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine, make_url
from app.config import settings

class DatabaseConfigurationError(RuntimeError):
    """Raised when database configuration is invalid."""

    pass


def get_secret_value(value) -> str:
    """Extract a configured value without logging it."""

    if hasattr(value, "get_secret_value"):
        value = value.get_secret_value()

    return str(value or "").strip()


def get_database_provider(
    provider: str | None = None,
) -> str:

    selected = (
        settings.DATABASE_PROVIDER
        if provider is None
        else provider
    )

    selected = selected.strip().lower()

    if selected not in {"sqlite", "postgresql"}:
        raise DatabaseConfigurationError(
            f"Unsupported database provider: {selected}"
        )

    return selected


def get_database_url(
    provider: str | None = None,
) -> str:

    selected = get_database_provider(provider)

    if selected == "sqlite":
        database_url = get_secret_value(
            settings.DATABASE_URL
        )

    else:
        database_url = get_secret_value(
            settings.SUPABASE_DATABASE_URL
        )

    if not database_url:
        raise DatabaseConfigurationError(
            f"Database URL missing for {selected}."
        )

    try:
        parsed_url = make_url(database_url)

    except Exception:
        raise DatabaseConfigurationError(
            "Invalid database URL configuration."
        ) from None

    if parsed_url.get_backend_name() != selected:
        raise DatabaseConfigurationError(
            "Database URL does not match the provider."
        )

    if selected == "postgresql":

        if parsed_url.drivername != "postgresql+psycopg":
            raise DatabaseConfigurationError(
                "PostgreSQL must use the psycopg driver."
            )

        ssl_mode = parsed_url.query.get("sslmode")

        if ssl_mode not in {
            "require",
            "verify-ca",
            "verify-full",
        }:
            raise DatabaseConfigurationError(
                "PostgreSQL SSL must be enabled."
            )

    return database_url


def create_sqlite_engine() -> Engine:
    """Create the existing local SQLite engine."""

    database_url = get_database_url("sqlite")

    parsed_url = make_url(database_url)

    if parsed_url.database not in {
        None,
        "",
        ":memory:",
    }:
        Path(parsed_url.database).parent.mkdir(
            parents=True,
            exist_ok=True,
        )

    engine = create_engine(
        database_url,
        connect_args={
            "check_same_thread": False,
        },
        hide_parameters=True,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(
        dbapi_connection,
        connection_record,
    ):
        cursor = dbapi_connection.cursor()

        try:
            cursor.execute("PRAGMA foreign_keys=ON")

        finally:
            cursor.close()

    return engine


def validate_postgresql_pool() -> None:

    if settings.POSTGRES_POOL_SIZE <= 0:
        raise DatabaseConfigurationError(
            "PostgreSQL pool size must be positive."
        )

    if settings.POSTGRES_MAX_OVERFLOW < 0:
        raise DatabaseConfigurationError(
            "PostgreSQL overflow cannot be negative."
        )

    if settings.POSTGRES_POOL_TIMEOUT <= 0:
        raise DatabaseConfigurationError(
            "PostgreSQL pool timeout must be positive."
        )

    if settings.POSTGRES_POOL_RECYCLE <= 0:
        raise DatabaseConfigurationError(
            "PostgreSQL pool recycle must be positive."
        )

    if settings.POSTGRES_CONNECT_TIMEOUT <= 0:
        raise DatabaseConfigurationError(
            "PostgreSQL connect timeout must be positive."
        )


def create_postgresql_engine() -> Engine:
    """Create a lightweight Supabase PostgreSQL engine."""

    validate_postgresql_pool()

    database_url = get_database_url("postgresql")

    return create_engine(
        database_url,

        pool_pre_ping=True,

        pool_size=settings.POSTGRES_POOL_SIZE,

        max_overflow=settings.POSTGRES_MAX_OVERFLOW,

        pool_timeout=settings.POSTGRES_POOL_TIMEOUT,

        pool_recycle=settings.POSTGRES_POOL_RECYCLE,

        connect_args={
            "connect_timeout": (
                settings.POSTGRES_CONNECT_TIMEOUT
            ),
        },

        hide_parameters=True,
    )


def create_database_engine(
    provider: str | None = None,
) -> Engine:
    """Create an engine for the selected provider."""

    selected = get_database_provider(provider)

    if selected == "sqlite":
        return create_sqlite_engine()

    return create_postgresql_engine()
