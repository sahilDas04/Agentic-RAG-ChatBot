import json
import argparse
from app.database.engine_factory import (
    create_database_engine,
)
from app.database.schema_manager import (
    initialize_postgresql_schema,
    get_schema_information,
)


def main():

    parser = argparse.ArgumentParser(
        description="Initialize the cloud database."
    )

    parser.add_argument(
        "--apply",
        action="store_true",
        help="Create permanent PostgreSQL tables.",
    )

    args = parser.parse_args()

    engine = create_database_engine("postgresql")

    try:

        print("=" * 60)
        print("AGENTIC RAG CLOUD DATABASE SETUP")
        print("=" * 60)

        print("Current schema:")

        print(
            json.dumps(
                get_schema_information(engine),
                indent=4,
            )
        )

        if not args.apply:

            print(
                "\nInspection only. "
                "No schema changes were made."
            )

            return

        initialize_postgresql_schema(engine)

        information = get_schema_information(engine)

        print("\nUpdated schema:")

        print(
            json.dumps(
                information,
                indent=4,
            )
        )

        if not information["schema_ready"]:

            raise RuntimeError(
                "Cloud database initialization incomplete."
            )

        print(
            "\nCloud database initialized successfully."
        )

        print("=" * 60)

    finally:

        engine.dispose()


if __name__ == "__main__":
    main()
