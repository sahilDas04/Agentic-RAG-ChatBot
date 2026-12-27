import logging
import time
from functools import lru_cache
from google import genai
from google.genai import types, errors
from langchain_core.embeddings import Embeddings
from app.config import settings
from app.utils.vector_utils import (
    normalize_vector,
    VectorValidationError,
)

logger = logging.getLogger(__name__)


class GeminiEmbeddingError(RuntimeError):
    """Raised when Gemini embedding generation fails."""

    pass


class GeminiEmbeddingService(Embeddings):
    """
    Lightweight Gemini embedding service.

    Generates document and query embeddings using
    the Gemini API without loading local ML models.
    """

    def __init__(self):
        api_key = settings.GOOGLE_API_KEY

        if hasattr(api_key, "get_secret_value"):
            api_key = api_key.get_secret_value()

        if not api_key:
            raise ValueError("GOOGLE_API_KEY is missing.")

        self.model = settings.GEMINI_EMBEDDING_MODEL
        self.dimensions = settings.GEMINI_EMBEDDING_DIMENSIONS
        self.batch_size = settings.GEMINI_EMBEDDING_BATCH_SIZE
        self.max_retries = settings.GEMINI_EMBEDDING_MAX_RETRIES
        self.timeout = settings.GEMINI_EMBEDDING_TIMEOUT

        self.document_task_type = (
            settings.GEMINI_DOCUMENT_TASK_TYPE
        )

        self.query_task_type = (
            settings.GEMINI_QUERY_TASK_TYPE
        )

        if self.batch_size <= 0:
            raise ValueError("Batch size must be positive.")

        if self.dimensions <= 0:
            raise ValueError("Dimensions must be positive.")

        if self.max_retries < 0:
            raise ValueError("Retries cannot be negative.")

        if self.timeout <= 0:
            raise ValueError("Timeout must be positive.")

        self.client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=self.timeout * 1000,
                retry_options=types.HttpRetryOptions(
                    attempts=1
                ),
            ),
        )

        logger.info(
            "Gemini embedding service initialized: "
            "model=%s, dimensions=%s",
            self.model,
            self.dimensions,
        )

    def _normalize_vector(self, vector: list[float],) -> list[float]:
        """Validate and normalize Gemini embedding vectors."""

        try:
            return normalize_vector(
                vector,
                expected_dimensions=self.dimensions,
            )

        except VectorValidationError as error:
            raise GeminiEmbeddingError(
                str(error)
            ) from None
        
    def _embed_batch(
        self,
        texts: list[str],
        task_type: str,
    ) -> list[list[float]]:
        """Generate embeddings with controlled retries."""

        if not texts:
            return []

        if any(
            not isinstance(text, str) or not text.strip()
            for text in texts
        ):
            raise ValueError(
                "Embedding input cannot contain empty text."
            )

        for attempt in range(self.max_retries + 1):

            try:
                response = self.client.models.embed_content(
                    model=self.model,
                    contents=texts,
                    config=types.EmbedContentConfig(
                        task_type=task_type,
                        output_dimensionality=self.dimensions,
                    ),
                )

                if not response.embeddings:
                    raise GeminiEmbeddingError(
                        "Gemini returned no embeddings."
                    )

                vectors = [
                    self._normalize_vector(embedding.values)
                    for embedding in response.embeddings
                ]

                if len(vectors) != len(texts):
                    raise GeminiEmbeddingError(
                        "Embedding count does not match input count."
                    )

                return vectors

            except errors.APIError as error:
                status_code = getattr(error, "code", None)

                # Retry temporary server errors only.
                retryable = status_code in {
                    500,
                    502,
                    503,
                    504,
                }

                if (
                    not retryable
                    or attempt >= self.max_retries
                ):
                    raise GeminiEmbeddingError(
                        "Gemini embedding request failed. "
                        f"Status code: {status_code}."
                    ) from None

                delay = min(2 ** attempt, 8)

                logger.warning(
                    "Temporary Gemini embedding error. "
                    "Retrying in %s seconds.",
                    delay,
                )

                time.sleep(delay)

            except GeminiEmbeddingError:
                raise

            except Exception as error:
                raise GeminiEmbeddingError(
                    "Unexpected embedding request failure: "
                    f"{type(error).__name__}."
                ) from None

        raise GeminiEmbeddingError(
            "Embedding generation failed."
        )

    def embed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        """Generate embeddings for document chunks."""

        if not texts:
            return []

        all_embeddings = []

        for start in range(
            0,
            len(texts),
            self.batch_size,
        ):
            batch = texts[
                start:start + self.batch_size
            ]

            embeddings = self._embed_batch(
                texts=batch,
                task_type=self.document_task_type,
            )

            all_embeddings.extend(embeddings)

        logger.info(
            "Generated embeddings for %s document chunks.",
            len(all_embeddings),
        )

        return all_embeddings

    def embed_query(
        self,
        text: str,
    ) -> list[float]:
        """Generate an embedding for a search query."""

        embeddings = self._embed_batch(
            texts=[text],
            task_type=self.query_task_type,
        )

        return embeddings[0]

    def get_embedding_dimension(self) -> int:
        """Return the configured embedding dimensions."""

        return self.dimensions

    def get_model_name(self) -> str:
        """Return the configured Gemini model."""

        return self.model

    def close(self) -> None:
        """Release the Gemini HTTP client."""

        self.client.close()


@lru_cache(maxsize=1)
def get_gemini_embedding_service() -> GeminiEmbeddingService:
    """Return a reusable Gemini embedding service instance."""

    return GeminiEmbeddingService()
