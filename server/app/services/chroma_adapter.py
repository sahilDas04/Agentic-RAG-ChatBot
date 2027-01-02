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


class ChromaVectorStoreAdapter(
    BaseVectorStoreService
):

    def __init__(self, service=None):

        if service is None:

            from app.services.vector_store import (
                get_vector_store_service,
            )

            service = get_vector_store_service()

        self.service = service

        self.top_k = settings.TOP_K

        self.threshold = (
            settings.SIMILARITY_THRESHOLD
        )

    def add_documents(
        self,
        documents: list[Document],
        document_id: str,
    ) -> list[str]:

        for document in documents:

            if document.metadata.get("document_id") != document_id:

                raise VectorStoreError(
                    "Chunk document ID does not match."
                )

        return self.service.add_documents(
            documents=documents,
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
            "k": limit,
            "document_id": document_id,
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
            score_type="distance",
        )

    def get_document_chunks(
        self,
        document_id: str,
    ) -> list[Document]:

        result = self.service.get_document_chunks(
            document_id
        )

        ids = result.get("ids") or []

        contents = result.get("documents") or []

        metadatas = result.get("metadatas") or []

        if not (
            len(ids) == len(contents) == len(metadatas)
        ):

            raise VectorStoreError(
                "Invalid ChromaDB chunk response."
            )

        documents = []

        for chunk_id, content, metadata in zip(
            ids,
            contents,
            metadatas,
        ):

            chunk_metadata = dict(metadata or {})

            chunk_metadata.setdefault(
                "chunk_id",
                chunk_id,
            )

            chunk_metadata.setdefault(
                "document_id",
                document_id,
            )

            documents.append(
                Document(
                    page_content=content,
                    metadata=chunk_metadata,
                )
            )

        documents.sort(
            key=lambda item: item.metadata.get(
                "chunk_index", 0
            )
        )

        return documents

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

        return "chroma"
