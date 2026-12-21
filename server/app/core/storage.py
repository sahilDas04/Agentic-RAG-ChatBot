from pathlib import Path

from sqlalchemy.engine import make_url

from app.config import settings

from app.core.logging import logger


def initialize_storage():

    directories = [

        Path(settings.CHROMA_PATH),

        Path(settings.UPLOAD_PATH)

    ]

    database_url = make_url(
        settings.DATABASE_URL
    )

    if database_url.get_backend_name() == "sqlite":

        database_path = database_url.database

        if database_path and database_path != ":memory:":

            directories.append(
                Path(database_path).parent
            )

    for directory in directories:

        directory.mkdir(
            parents=True,
            exist_ok=True
        )

    logger.info(
        "Persistent storage initialized."
    )