from functools import lru_cache
from app.config import settings
from app.services.storage_base import (
    BaseStorageService,
    StorageError,
)


def get_storage_provider_name(
    provider: str | None = None,
) -> str:

    selected = (
        settings.STORAGE_PROVIDER
        if provider is None
        else provider
    )

    selected = selected.strip().lower()

    if selected not in {
        "local",
        "supabase",
    }:

        raise StorageError(
            "Unsupported storage provider."
        )

    return selected


@lru_cache(maxsize=2)
def _load_storage_provider(
    provider: str,
) -> BaseStorageService:

    if provider == "local":

        from app.services.local_storage import (
            LocalStorageService,
        )

        return LocalStorageService()

    if provider == "supabase":

        from app.services.supabase_storage import (
            SupabaseStorageService,
        )

        return SupabaseStorageService()

    raise StorageError(
        "Unsupported storage provider."
    )


def get_storage_provider(
    provider: str | None = None,
) -> BaseStorageService:

    selected = get_storage_provider_name(
        provider
    )

    return _load_storage_provider(
        selected
    )


def get_storage_provider_info(
    provider: str | None = None,
) -> dict:

    selected = get_storage_provider_name(
        provider
    )

    if selected == "local":

        return {
            "provider": "local",
            "persistent": True,
            "scope": "local-filesystem",
        }

    return {
        "provider": "supabase",
        "bucket": settings.SUPABASE_BUCKET,
        "persistent": True,
        "scope": "cloud-object-storage",
        "public": False,
    }


def clear_storage_provider_cache() -> None:

    _load_storage_provider.cache_clear()
