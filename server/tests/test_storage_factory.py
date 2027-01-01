from unittest.mock import patch
import pytest
from app.services.storage_factory import (
    get_storage_provider,
    get_storage_provider_name,
    get_storage_provider_info,
    clear_storage_provider_cache,
)
from app.services.storage_base import StorageError


@pytest.fixture(autouse=True)
def reset_cache():

    clear_storage_provider_cache()

    yield

    clear_storage_provider_cache()


def test_default_provider():

    assert (
        get_storage_provider_name()
        == "local"
    )


def test_provider_normalization():

    assert get_storage_provider_name(
        " SUPABASE "
    ) == "supabase"


def test_invalid_provider():

    with pytest.raises(StorageError):

        get_storage_provider("unknown")


def test_local_provider():

    with patch(
        "app.services.local_storage.LocalStorageService"
    ) as mock_service:

        result = get_storage_provider("local")

        assert result is mock_service.return_value


def test_supabase_provider():

    with patch(
        "app.services.supabase_storage.SupabaseStorageService"
    ) as mock_service:

        result = get_storage_provider(
            "supabase"
        )

        assert result is mock_service.return_value


def test_provider_cache():

    with patch(
        "app.services.local_storage.LocalStorageService"
    ) as mock_service:

        first = get_storage_provider("local")

        second = get_storage_provider("local")

        assert first is second

        mock_service.assert_called_once()


def test_local_provider_information():

    info = get_storage_provider_info("local")

    assert info["provider"] == "local"

    assert info["scope"] == "local-filesystem"


def test_supabase_provider_information():

    info = get_storage_provider_info(
        "supabase"
    )

    assert info["provider"] == "supabase"

    assert info["public"] is False
