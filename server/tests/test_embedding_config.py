
from app.config import settings


def test_embedding_provider():
    assert settings.EMBEDDING_PROVIDER in {
        "huggingface",
        "gemini",
    }

    print("\nEmbedding provider configuration valid.")


def test_gemini_embedding_model():
    assert settings.GEMINI_EMBEDDING_MODEL
    assert settings.GEMINI_EMBEDDING_DIMENSIONS == 768

    print("\nGemini embedding model configuration valid.")


def test_gemini_embedding_parameters():
    assert settings.GEMINI_EMBEDDING_BATCH_SIZE > 0
    assert settings.GEMINI_EMBEDDING_MAX_RETRIES >= 0
    assert settings.GEMINI_EMBEDDING_TIMEOUT > 0

    print("\nGemini embedding parameters valid.")


def test_gemini_embedding_task_types():
    assert (
        settings.GEMINI_DOCUMENT_TASK_TYPE
        == "RETRIEVAL_DOCUMENT"
    )

    assert (
        settings.GEMINI_QUERY_TASK_TYPE
        == "RETRIEVAL_QUERY"
    )

    print("\nGemini embedding task types valid.")
