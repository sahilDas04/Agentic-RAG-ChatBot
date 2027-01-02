import subprocess
import sys
import pytest

@pytest.mark.parametrize(
    "module_name",
    [
        "torch",
        "sentence_transformers",
        "chromadb",
    ],
)
def test_pgvector_lightweight_imports(
    module_name,
):

    code = """
import sys

from unittest.mock import patch

from app.services.pgvector_store import (
    PgVectorStoreService,
)

with patch(
    "app.services.gemini_embeddings.genai.Client"
):

    storage = PgVectorStoreService()

    try:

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

        storage.close()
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
