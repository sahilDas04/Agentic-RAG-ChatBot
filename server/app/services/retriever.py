from math import isfinite
from numbers import Real

from app.config import settings

from app.services.vector_store_base import (
    BaseVectorStoreService,
    VectorStoreError,
)

from app.services.vector_store_factory import (
    get_vector_store_provider,
    get_vector_store_provider_info,
)


class RetrieverService:

    def __init__(
        self,
        vector_store: BaseVectorStoreService | None = None,
        session_factory=None,
    ):

        self.vector_store = (
            get_vector_store_provider()
            if vector_store is None
            else vector_store
        )

        self.session_factory = session_factory

    # ==========================================
    # Ready document lookup
    # ==========================================

    def _get_ready_document_ids(
        self,
        document_ids: list[str] | None = None,
    ) -> list[str]:

        from app.services.ready_documents import (
            get_ready_document_ids,
        )

        session_factory = self.session_factory

        if session_factory is None:

            from app.database.database import SessionLocal

            session_factory = SessionLocal

        with session_factory() as db:

            return get_ready_document_ids(
                db=db,
                document_ids=document_ids,
            )

    # ==========================================
    # Provider-specific threshold
    # ==========================================

    def get_similarity_threshold(self) -> float:

        provider = self.vector_store.get_provider_name()

        information = get_vector_store_provider_info(
            provider
        )

        return information["similarity_threshold"]

    # ==========================================
    # Semantic retrieval
    # ==========================================

    def retrieve(
        self,
        query: str,
        k: int | None = None,
        document_id: str | None = None,
        similarity_threshold: float | None = None,
    ) -> list[dict]:

        if not isinstance(query, str) or not query.strip():

            raise ValueError(
                "Query cannot be empty."
            )

        query = query.strip()

        k = settings.TOP_K if k is None else k

        threshold = (
            self.get_similarity_threshold()
            if similarity_threshold is None
            else similarity_threshold
        )

        if (
            isinstance(k, bool)
            or not isinstance(k, int)
            or k <= 0
        ):

            raise ValueError(
                "k must be a positive integer."
            )

        if (
            isinstance(threshold, bool)
            or not isinstance(threshold, Real)
            or not isfinite(threshold)
            or not -1.0 <= threshold <= 1.0
        ):

            raise ValueError(
                "Similarity threshold must be between -1 and 1."
            )

        threshold = float(threshold)

        if document_id is not None:

            if (
                not isinstance(document_id, str)
                or not document_id.strip()
            ):

                raise ValueError(
                    "Invalid document ID."
                )

        # Identify eligible documents before vector search.
        ready_ids = self._get_ready_document_ids(
            [document_id]
            if document_id is not None
            else None
        )

        if not ready_ids:

            return []

        ready_set = set(ready_ids)

        # Search only ready documents.
        results = self.vector_store.similarity_search_with_score(
            query=query,
            top_k=k,
            document_id=document_id,
            threshold=threshold,
            allowed_document_ids=ready_ids,
        )

        retrieved_chunks = []

        for document, score in results:

            if (
                isinstance(score, bool)
                or not isinstance(score, Real)
                or not isfinite(score)
                or not -1.0 <= score <= 1.0
            ):

                raise VectorStoreError(
                    "Invalid similarity score received."
                )

            similarity = float(score)

            if similarity < threshold:

                continue

            metadata = dict(document.metadata)

            result_document_id = metadata.get(
                "document_id"
            )

            # Reject missing or unexpected document IDs.
            if (
                not isinstance(result_document_id, str)
                or result_document_id not in ready_set
            ):

                continue

            if (
                document_id is not None
                and result_document_id != document_id
            ):

                continue

            retrieved_chunks.append({
                "content": document.page_content,
                "metadata": metadata,
                "distance": 1.0 - similarity,
                "similarity": similarity,
            })

        # Recheck readiness after vector search.
        if retrieved_chunks:

            result_ids = list(
                dict.fromkeys(
                    chunk["metadata"]["document_id"]
                    for chunk in retrieved_chunks
                )
            )

            still_ready = set(
                self._get_ready_document_ids(
                    result_ids
                )
            )

            retrieved_chunks = [
                chunk
                for chunk in retrieved_chunks
                if chunk["metadata"]["document_id"]
                in still_ready
            ]

        # Rank valid results.
        retrieved_chunks.sort(
            key=lambda chunk: chunk["similarity"],
            reverse=True,
        )

        retrieved_chunks = retrieved_chunks[:k]

        for rank, chunk in enumerate(
            retrieved_chunks,
            start=1,
        ):

            chunk["rank"] = rank

        return retrieved_chunks

    # ==========================================
    # Context formatting
    # ==========================================

    def format_context(
        self,
        retrieved_chunks: list[dict],
    ) -> str:

        if not retrieved_chunks:

            return ""

        context_parts = []

        for chunk in retrieved_chunks:

            metadata = chunk["metadata"]

            context = (
                f"[Source {chunk['rank']}]\n"
                f"Document: "
                f"{metadata.get('source', 'Unknown')}\n"
                f"Page: "
                f"{metadata.get('page', 'Unknown')}\n"
                f"Content:\n{chunk['content']}"
            )

            context_parts.append(context)

        return "\n\n".join(context_parts)

    # ==========================================
    # Source citations
    # ==========================================

    def extract_sources(
        self,
        retrieved_chunks: list[dict],
    ) -> list[dict]:

        sources = []

        for chunk in retrieved_chunks:

            metadata = chunk["metadata"]

            sources.append({
                "source_id": chunk["rank"],

                "document_id": metadata.get(
                    "document_id"
                ),

                "file_name": metadata.get(
                    "source",
                    "Unknown",
                ),

                "page": metadata.get("page"),

                "chunk_id": metadata.get("chunk_id"),

                "similarity": round(
                    chunk["similarity"],
                    4,
                ),
            })

        return sources

    # ==========================================
    # Complete retrieval response
    # ==========================================

    def retrieve_context(
        self,
        query: str,
        k: int | None = None,
        document_id: str | None = None,
        similarity_threshold: float | None = None,
    ) -> dict:

        chunks = self.retrieve(
            query=query,
            k=k,
            document_id=document_id,
            similarity_threshold=similarity_threshold,
        )

        return {
            "query": query.strip(),
            "document_id": document_id,
            "total_chunks": len(chunks),
            "has_context": bool(chunks),
            "context": self.format_context(chunks),
            "sources": self.extract_sources(chunks),
            "chunks": chunks,
        }


def get_retriever_service() -> RetrieverService:

    return RetrieverService()