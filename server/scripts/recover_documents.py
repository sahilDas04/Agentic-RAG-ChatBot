import argparse
import json
from app.database.database import (
    SessionLocal,
    dispose_database,
)
from app.services.document_recovery import (
    DocumentRecoveryService,
)

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Inspect or recover incomplete "
            "Agentic RAG documents."
        )
    )

    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply recovery operations.",
    )

    parser.add_argument(
        "--confirm-offline",
        action="store_true",
        help=(
            "Confirm all application workers "
            "have been stopped."
        ),
    )

    args = parser.parse_args()

    if (
        args.apply
        and not args.confirm_offline
    ):

        parser.error(
            "--apply requires --confirm-offline"
        )

    try:

        with SessionLocal() as db:

            recovery = DocumentRecoveryService(
                db=db
            )

            report = recovery.run(
                dry_run=not args.apply,
                maintenance_confirmed=(
                    args.confirm_offline
                ),
            )

            print(
                json.dumps(
                    report,
                    indent=4,
                )
            )

            return (
                1
                if report["failed"] > 0
                else 0
            )

    except Exception as error:

        print(
            json.dumps({
                "status": "error",
                "error_type": type(error).__name__,
                "message": (
                    "Document recovery could "
                    "not be completed."
                ),
            }, indent=4)
        )

        return 1

    finally:

        dispose_database()


if __name__ == "__main__":

    raise SystemExit(main())
