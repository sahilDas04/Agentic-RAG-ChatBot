from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.config import settings


def main():
    url = make_url(
        settings.SUPABASE_DATABASE_URL.get_secret_value()
    )

    url = url.set(
        drivername="postgresql+psycopg"
    )

    url = url.update_query_dict({
        "sslmode": "require"
    })

    engine = create_engine(
        url,
        pool_pre_ping=True,
        connect_args={
            "connect_timeout": 15
        },
    )

    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("SELECT 1")
            )

            print("Database connection successful!")
            print("Result:", result.scalar())

            version = connection.execute(
                text("SELECT version()")
            )

            print("Database version:", version.scalar())

    except Exception as error:
        print("Database connection failed.")
        print("Error type:", type(error).__name__)
        raise SystemExit(1) from None

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()