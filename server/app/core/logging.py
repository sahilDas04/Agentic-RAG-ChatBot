import logging

from app.config import settings


def configure_logging():

    logging.basicConfig(

        level=getattr(
            logging,
            settings.LOG_LEVEL.upper(),
            logging.INFO
        ),

        format=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(name)s | "
            "%(message)s"
        )

    )

    logging.getLogger("httpx").setLevel(
        logging.WARNING
    )

    logging.getLogger("httpcore").setLevel(
        logging.WARNING
    )


logger = logging.getLogger("agentic_rag")