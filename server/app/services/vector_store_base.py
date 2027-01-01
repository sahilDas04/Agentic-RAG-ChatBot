from abc import ABC, abstractmethod
from langchain_core.documents import Document


class VectorStoreError(RuntimeError):
    """Base vector store error."""

    pass


class VectorStoreConfigurationError(VectorStoreError):
    """Invalid vector store configuration."""

    pass


class BaseVectorStoreService(ABC):

    @abstractmethod
    def add_documents(
        self,
        documents: list[Document],
        document_id: str,
    ) -> list[str]:

        raise NotImplementedError

    @abstractmethod
    def similarity_search_with_score(
        self,
        query: str,
        top_k: int | None = None,
        document_id: str | None = None,
        threshold: float | None = None,
        allowed_document_ids: list[str] | None = None,
    ) -> list[tuple[Document, float]]:

        raise NotImplementedError

    @abstractmethod
    def get_document_chunks(
        self,
        document_id: str,
    ) -> list[Document]:

        raise NotImplementedError

    @abstractmethod
    def delete_document(
        self,
        document_id: str,
    ) -> int:

        raise NotImplementedError

    @abstractmethod
    def count(self) -> int:

        raise NotImplementedError

    @abstractmethod
    def get_provider_name(self) -> str:

        raise NotImplementedError
