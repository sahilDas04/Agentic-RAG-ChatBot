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
def test_cloud_provider_avoids_heavy_imports(module_name):
    code = """
import sys
from unittest.mock import patch
from app.services.embedding_factory import get_embedding_provider

with patch("app.services.gemini_embeddings.genai.Client"):
    service = get_embedding_provider("gemini")

    module_name = sys.argv[1]

    assert not any(
        name == module_name
        or name.startswith(module_name + ".")
        for name in sys.modules
    ), f"Unexpected heavy import: {module_name}"

    service.close()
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
