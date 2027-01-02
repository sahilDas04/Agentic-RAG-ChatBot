from functools import lru_cache
from pathlib import Path
from langchain_chroma import Chroma
from langchain_core.documents import Document
from app.config import settings
from app.services.embeddings import get_embedding_service
from app.utils.vector_store_utils import resolve_document_scope

class VectorStoreService:
    def __init__(self, persist_directory: str | None=None, collection_name: str | None=None):
        self.persist_directory = (
            persist_directory or settings.CHROMA_PATH
        )

        self.collection_name = (
            collection_name or settings.COLLECTION_NAME
        )

        # Storage directory creation
        Path(self.persist_directory).mkdir(
            parents=True,
            exist_ok = True
        )

        # Reuse existing embedding model
        embedding_service = get_embedding_service()


        # Initialize persistent ChromaDB
        self.vector_store = Chroma(
            collection_name=self.collection_name,
            persist_directory=self.persist_directory,
            embedding_function=(
                embedding_service.get_embedding_model()
            ),
            collection_metadata={
                "hnsw:space": "cosine"
            }
        )

    def add_documents(self, documents: list[Document]) -> list[str]:
        if not documents:
            raise ValueError("No documents provided")

        # Extracting unique chunks IDs
        ids = [
            document.metadata["chunk_id"]
            for document in documents
        ]

        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate chunk ids found...")

        # Generating the store embeddings
        stored_ids = self.vector_store.add_documents(
            documents=documents,
            ids=ids
        )

        return stored_ids

    def similarity_search(self, query:str, k:int | None=None, document_id: str | None=None) -> list[Document]:
        if not query.strip():
            raise ValueError("Query cannot be empty...")

        k = settings.TOP_K if k is None else k

        if k <= 0:
            raise ValueError("K must be greater than zero....")

        metadata_filter = (
            {"document_id": document_id}
            if document_id else None
        )

        return self.vector_store.similarity_search(
            query=query,
            k=k,
            filter=metadata_filter
        )

    def similarity_search_with_score(
        self,
        query: str,
        k: int | None = None,
        document_id: str | None = None,
        allowed_document_ids: list[str] | None = None,
    ) -> list[tuple[Document, float]]:

        if not isinstance(query, str) or not query.strip():

            raise ValueError(
                "Query cannot be empty."
            )

        k = settings.TOP_K if k is None else k

        if k <= 0:

            raise ValueError(
                "k must be greater than zero."
            )

        scope = resolve_document_scope(
            document_id=document_id,
            allowed_document_ids=allowed_document_ids,
        )

        if scope == []:

            return []

        if scope is None:

            metadata_filter = None

        elif len(scope) == 1:

            metadata_filter = {
                "document_id": scope[0]
            }

        else:

            metadata_filter = {
                "document_id": {
                    "$in": scope
                }
            }

        return self.vector_store.similarity_search_with_score(
            query=query,
            k=k,
            filter=metadata_filter,
        )

    def get_document_chunks(self, document_id: str) -> dict:
        return self.vector_store.get(
            where={"document_id": document_id},
            include=["documents", "metadatas"]
        )

    def delete_document(self, document_id: str) -> int:

        # Find all chunks belonging to the document
        result = self.get_document_chunks(document_id)

        ids = result["ids"]

        if not ids:
            return 0

        # Deleting the matching chunks
        self.vector_store.delete(ids=ids)

        return len(ids)

    def count(self) -> int:

        return len(
            self.vector_store.get(include=[])["ids"]
        )

    def get_vector_store(self) -> Chroma:

        return self.vector_store

@lru_cache
def get_vector_store_service() -> VectorStoreService:

    return VectorStoreService()
