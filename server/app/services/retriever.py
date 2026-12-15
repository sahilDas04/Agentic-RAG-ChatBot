from functools import lru_cache

from app.config import settings
from app.services.vector_store import (
    VectorStoreService,
    get_vector_store_service
)


class RetrieverService:

    def __init__(self, vector_store: VectorStoreService | None = None):

        self.vector_store = (
            vector_store or get_vector_store_service()
        )

    def retrieve(self, query: str, k: int | None = None, document_id: str | None = None, similarity_threshold: float | None = None) -> list[dict]:

        query = query.strip()

        if not query:
            raise ValueError("Query cannot be empty.")

        # Default retrieval configuration
        k = settings.TOP_K if k is None else k

        threshold = (
            settings.SIMILARITY_THRESHOLD
            if similarity_threshold is None
            else similarity_threshold
        )

        # Validate parameters
        if k <= 0:
            raise ValueError(
                "k must be greater than zero."
            )

        if not -1.0 <= threshold <= 1.0:
            raise ValueError(
                "Similarity threshold must be between -1 and 1."
            )

        # Retrieve documents from ChromaDB
        results = self.vector_store.similarity_search_with_score(
            query=query,
            k=k,
            document_id=document_id
        )

        retrieved_chunks = []

        for document, distance in results:

            # Convert cosine distance to similarity
            similarity = max(
                -1.0,
                min(1.0, 1.0 - float(distance))
            )

            # Filter irrelevant chunks
            if similarity < threshold:
                continue

            retrieved_chunks.append({
                "content": document.page_content,
                "metadata": document.metadata,
                "distance": float(distance),
                "similarity": similarity
            })

        # Rank by similarity
        retrieved_chunks.sort(
            key=lambda chunk: chunk["similarity"],
            reverse=True
        )

        # Assign rank
        for rank, chunk in enumerate(
            retrieved_chunks,
            start=1
        ):

            chunk["rank"] = rank

        return retrieved_chunks

    def format_context(self, retrieved_chunks: list[dict]) -> str:

        if not retrieved_chunks:
            return ""

        context_parts = []

        for chunk in retrieved_chunks:

            metadata = chunk["metadata"]

            context = (
                f"[Source {chunk['rank']}]\n"
                f"Document: {metadata.get('source', 'Unknown')}\n"
                f"Page: {metadata.get('page', 'Unknown')}\n"
                f"Content:\n{chunk['content']}"
            )

            context_parts.append(context)

        return "\n\n".join(context_parts)

    def extract_sources(self, retrieved_chunks: list[dict]) -> list[dict]:

        sources = []

        for chunk in retrieved_chunks:

            metadata = chunk["metadata"]

            sources.append({
                "source_id": chunk["rank"],
                "document_id": metadata.get("document_id"),
                "file_name": metadata.get("source", "Unknown"),
                "page": metadata.get("page"),
                "chunk_id": metadata.get("chunk_id"),
                "similarity": round(chunk["similarity"], 4)
            })

        return sources

    def retrieve_context(self, query: str, k: int | None = None, document_id: str | None = None, similarity_threshold: float | None = None) -> dict:

        # Retrieve relevant chunks
        chunks = self.retrieve(
            query=query,
            k=k,
            document_id=document_id,
            similarity_threshold=similarity_threshold
        )

        # Prepare final retrieval response
        return {
            "query": query.strip(),
            "document_id": document_id,
            "total_chunks": len(chunks),
            "has_context": bool(chunks),
            "context": self.format_context(chunks),
            "sources": self.extract_sources(chunks),
            "chunks": chunks
        }


@lru_cache(maxsize=1)
def get_retriever_service() -> RetrieverService:

    return RetrieverService()