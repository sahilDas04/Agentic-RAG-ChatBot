import subprocess
import sys
import pytest


@pytest.mark.parametrize(
    "module_name",
    [
        "torch",
        "sentence_transformers",
        "chromadb",
        "app.services.vector_store",
        "app.services.embeddings",
    ],
)
def test_cloud_provider_lazy_imports(
    module_name,
):

    code = """
import sys

from unittest.mock import patch

from app.services.vector_store_factory import (
    get_vector_store_provider,
)

with patch(
    "app.services.gemini_embeddings.genai.Client"
):

    provider = get_vector_store_provider(
        "pgvector"
    )

    try:

        assert provider.get_provider_name() == (
            "pgvector"
        )

        module_name = sys.argv[1]

        loaded = any(
            name == module_name
            or name.startswith(module_name + ".")
            for name in sys.modules
        )

        assert not loaded, (
            f"Unexpected module loaded: {module_name}"
        )

    finally:

        provider.service.close()
"""

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            code,
            module_name,
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
