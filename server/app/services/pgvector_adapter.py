from langchain_core.documents import Document
from app.config import settings
from app.services.vector_store_base import (
    BaseVectorStoreService,
    VectorStoreError,
)
from app.utils.vector_store_utils import (
    validate_search_parameters,
    filter_and_rank_results,
    resolve_document_scope,
)


class PgVectorStoreAdapter(
    BaseVectorStoreService
):

    def __init__(self, service=None):

        if service is None:

            from app.services.pgvector_store import (
                get_pgvector_store_service,
            )

            service = get_pgvector_store_service()

        self.service = service

        self.top_k = settings.TOP_K

        self.threshold = (
            settings.GEMINI_SIMILARITY_THRESHOLD
        )

    def add_documents(
        self,
        documents: list[Document],
        document_id: str,
    ) -> list[str]:

        return self.service.add_documents(
            documents=documents,
            document_id=document_id,
        )

    def similarity_search_with_score(
        self,
        query: str,
        top_k: int | None = None,
        document_id: str | None = None,
        threshold: float | None = None,
        allowed_document_ids: list[str] | None = None,
    ) -> list[tuple[Document, float]]:

        limit = self.top_k if top_k is None else top_k

        minimum_similarity = (
            self.threshold
            if threshold is None
            else threshold
        )

        validate_search_parameters(
            limit,
            minimum_similarity,
        )

        if not isinstance(query, str) or not query.strip():

            raise VectorStoreError(
                "Search query cannot be empty."
            )

        scope = resolve_document_scope(
            document_id=document_id,
            allowed_document_ids=allowed_document_ids,
        )

        if scope == []:

            return []

        search_options = {
            "query": query,
            "top_k": limit,
            "document_id": document_id,
            "threshold": minimum_similarity,
        }

        if allowed_document_ids is not None:

            search_options["allowed_document_ids"] = scope

        results = self.service.similarity_search_with_score(
            **search_options
        )

        if allowed_document_ids is not None:

            allowed = set(scope)

            results = [
                (document, score)
                for document, score in results
                if document.metadata.get("document_id")
                in allowed
            ]

        return filter_and_rank_results(
            results=results,
            top_k=limit,
            threshold=minimum_similarity,
            score_type="similarity",
        )

    def get_document_chunks(
        self,
        document_id: str,
    ) -> list[Document]:

        return self.service.get_document_chunks(
            document_id
        )

    def delete_document(
        self,
        document_id: str,
    ) -> int:

        return self.service.delete_document(
            document_id
        )

    def count(self) -> int:

        return self.service.count()

    def get_provider_name(self) -> str:

        return "pgvector"
