from functools import lru_cache
import torch
from langchain_huggingface import HuggingFaceEmbeddings
from app.config import settings

class EmbeddingService:
    def __init__(self):

        # Checking the gpu availaibility
        self.device = (
            "cuda" if torch.cuda.is_available()
            else "cpu"
        )

        # Initialize embedding model
        self.model = HuggingFaceEmbeddings(
            model_name = settings.EMBEDDING_MODEL,

            model_kwargs = {
                "device": self.device
            },

            encode_kwargs = {
                "normalize_embeddings": True,
                "batch_size": 32
            }
        )

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            raise ValueError("No text provided.")

        if any(not text.strip() for text in texts):
            raise ValueError("Empty text is not allowed..")

        return self.model.embed_documents(texts)

    def embed_query(self, query: str) -> list[float]:
        if not query.strip():
            raise ValueError("Query cannot be empty...")

        return self.model.embed_query(query)

    def get_embedding_model(self) -> HuggingFaceEmbeddings:
        return self.model

@lru_cache(maxsize=1)
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()