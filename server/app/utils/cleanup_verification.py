class CleanupVerificationError(RuntimeError):
    """Resource cleanup could not be verified."""

    pass


def verify_vector_cleanup(
    vector_store,
    document_id: str,
) -> None:

    remaining_chunks = (
        vector_store.get_document_chunks(
            document_id
        )
    )

    if not isinstance(remaining_chunks, list):

        raise CleanupVerificationError(
            "Invalid vector verification response."
        )

    if remaining_chunks:

        raise CleanupVerificationError(
            "Document vector chunks still exist."
        )


def verify_storage_cleanup(
    storage_service,
    object_path: str,
) -> None:

    exists = storage_service.file_exists(
        object_path
    )

    if exists is not False:

        raise CleanupVerificationError(
            "Document storage object still exists "
            "or could not be verified."
        )


def verify_legacy_file_cleanup(
    file_path,
) -> None:

    try:

        file_path.lstat()

    except FileNotFoundError:

        return

    except OSError:

        raise CleanupVerificationError(
            "Legacy file verification failed."
        ) from None

    raise CleanupVerificationError(
        "Legacy document file still exists."
    )
