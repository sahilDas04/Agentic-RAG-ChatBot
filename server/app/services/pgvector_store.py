import logging
import json
from functools import lru_cache
from uuid import uuid4
from sqlalchemy import (
    select,
    delete,
    insert,
    func,
    text,
)
from sqlalchemy.orm import sessionmaker
from langchain_core.documents import Document
from app.config import settings
from app.database.engine_factory import (
    create_database_engine,
)
from app.database.models import DocumentModel
from app.database.vector_models import DocumentChunk
from app.services.embedding_factory import (
    get_embedding_provider,
)
from app.utils.pgvector_utils import (
    prepare_pgvector_embedding,
    validate_pgvector_configuration,
)
from app.utils.vector_store_utils import resolve_document_scope

logger = logging.getLogger(__name__)


class PgVectorStoreError(RuntimeError):
    """Raised when a vector store operation fails."""

    pass


class PgVectorStoreService:

    def __init__(
        self,
        engine=None,
        embedding_service=None,
    ):

        validate_pgvector_configuration()

        self.dimensions = settings.PGVECTOR_DIMENSIONS

        self.model = settings.GEMINI_EMBEDDING_MODEL

        self.top_k = settings.TOP_K

        self.threshold = (
            settings.GEMINI_SIMILARITY_THRESHOLD
        )

        self.batch_size = (
            settings.PGVECTOR_INSERT_BATCH_SIZE
        )

        if self.batch_size <= 0:

            raise PgVectorStoreError(
                "Insertion batch size must be positive."
            )

        self._owns_engine = engine is None

        self.engine = (
            engine
            if engine is not None
            else create_database_engine("postgresql")
        )

        if self.engine.dialect.name != "postgresql":

            raise PgVectorStoreError(
                "pgvector requires PostgreSQL."
            )

        self.SessionLocal = sessionmaker(
            bind=self.engine,
            autoflush=False,
            expire_on_commit=False,
        )

        self.embedding_service = (
            embedding_service
            if embedding_service is not None
            else get_embedding_provider("gemini")
        )

    def _prepare_vector(
        self,
        vector,
    ) -> list[float]:

        try:

            return prepare_pgvector_embedding(
                vector
            )

        except ValueError:

            raise PgVectorStoreError(
                "Invalid embedding vector."
            ) from None

    def add_documents(
        self,
        documents: list[Document],
        document_id: str,
    ) -> list[str]:

        if not documents:

            return []

        texts = []

        for document in documents:

            content = document.page_content

            if (
                not isinstance(content, str)
                or not content.strip()
            ):

                raise PgVectorStoreError(
                    "Document chunk cannot be empty."
                )

            texts.append(content)

        # Verify the parent document exists before
        # consuming Gemini embedding quota.
        with self.SessionLocal() as session:

            parent = session.get(
                DocumentModel,
                document_id,
            )

            if parent is None:

                raise PgVectorStoreError(
                    "Parent document does not exist."
                )

        try:

            embeddings = (
                self.embedding_service.embed_documents(
                    texts
                )
            )

            if len(embeddings) != len(documents):

                raise PgVectorStoreError(
                    "Embedding count mismatch."
                )

            rows = []

            chunk_ids = []

            for index, (document, embedding) in enumerate(
                zip(documents, embeddings)
            ):

                chunk_id = str(uuid4())

                metadata = dict(
                    document.metadata or {}
                )

                metadata["document_id"] = document_id

                metadata["chunk_id"] = chunk_id

                metadata["chunk_index"] = index

                # Validate JSON compatibility.
                json.dumps(
                    metadata,
                    allow_nan=False,
                )

                rows.append({
                    "id": chunk_id,

                    "document_id": document_id,

                    "chunk_index": index,

                    "content": document.page_content,

                    "chunk_metadata": metadata,

                    "embedding": self._prepare_vector(
                        embedding
                    ),

                    "embedding_model": self.model,
                })

                chunk_ids.append(chunk_id)

            # All insert batches share one transaction.
            # If any batch fails, every batch rolls back.
            with self.SessionLocal.begin() as session:

                for start in range(
                    0,
                    len(rows),
                    self.batch_size,
                ):

                    batch = rows[
                        start:start + self.batch_size
                    ]

                    session.execute(
                        insert(DocumentChunk),
                        batch,
                    )

            return chunk_ids

        except PgVectorStoreError:

            raise

        except Exception as error:

            logger.warning(
                "Vector insertion failed: %s",
                type(error).__name__,
            )

            raise PgVectorStoreError(
                "Document vector insertion failed."
            ) from None

    def similarity_search_by_vector(
        self,
        query_vector: list[float],
        top_k: int | None = None,
        document_id: str | None = None,
        threshold: float | None = None,
        allowed_document_ids: list[str] | None = None,
    ) -> list[tuple[Document, float]]:

        limit = (
            self.top_k
            if top_k is None
            else top_k
        )

        minimum_similarity = (
            self.threshold
            if threshold is None
            else threshold
        )

        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or limit <= 0
        ):

            raise PgVectorStoreError(
                "Top-K must be a positive integer."
            )

        if not -1 <= minimum_similarity <= 1:

            raise PgVectorStoreError(
                "Invalid similarity threshold."
            )

        scope = resolve_document_scope(
            document_id=document_id,
            allowed_document_ids=allowed_document_ids,
        )

        if scope == []:

            return []

        vector = self._prepare_vector(
            query_vector
        )

        vector_text = json.dumps(
            vector,
            separators=(",", ":"),
            allow_nan=False,
        )

        distance_expression = """
            embedding
            OPERATOR(extensions.<=>)
            CAST(:query_vector AS extensions.vector)
        """

        query = f"""
            SELECT
                id,
                document_id,
                chunk_index,
                content,
                chunk_metadata,
                1 - ({distance_expression})
                    AS similarity

            FROM public.document_chunks

            WHERE embedding_model = :embedding_model

            AND ({distance_expression})
                <= :maximum_distance
        """

        parameters = {
            "query_vector": vector_text,

            "embedding_model": self.model,

            "maximum_distance": (
                1.0 - minimum_similarity
            ),

            "top_k": limit,
        }

        if document_id is not None:

            query += """
                AND document_id = :document_id
            """

            parameters["document_id"] = document_id

        if allowed_document_ids is not None:

            placeholders = []

            for index, allowed_id in enumerate(scope):

                parameter_name = (
                    f"allowed_document_{index}"
                )

                placeholders.append(
                    f":{parameter_name}"
                )

                parameters[parameter_name] = allowed_id

            query += (
                " AND document_id IN ("
                + ", ".join(placeholders)
                + ") "
            )

        query += f"""
            ORDER BY
                ({distance_expression}) ASC,
                id ASC

            LIMIT :top_k
        """

        try:

            with self.SessionLocal() as session:

                rows = session.execute(
                    text(query),
                    parameters,
                ).mappings().all()

                results = []

                for row in rows:

                    metadata = dict(
                        row["chunk_metadata"] or {}
                    )

                    metadata["document_id"] = (
                        row["document_id"]
                    )

                    metadata["chunk_id"] = row["id"]

                    metadata["chunk_index"] = (
                        row["chunk_index"]
                    )

                    similarity = max(
                        -1.0,
                        min(
                            1.0,
                            float(row["similarity"]),
                        ),
                    )

                    document = Document(
                        page_content=row["content"],
                        metadata=metadata,
                    )

                    results.append(
                        (document, similarity)
                    )

                return results

        except Exception as error:

            logger.warning(
                "Vector retrieval failed: %s",
                type(error).__name__,
            )

            raise PgVectorStoreError(
                "Semantic vector search failed."
            ) from None

    def similarity_search_with_score(
        self,
        query: str,
        top_k: int | None = None,
        document_id: str | None = None,
        threshold: float | None = None,
        allowed_document_ids: list[str] | None = None,
    ) -> list[tuple[Document, float]]:

        if (
            not isinstance(query, str)
            or not query.strip()
        ):

            raise PgVectorStoreError(
                "Search query cannot be empty."
            )

        scope = resolve_document_scope(
            document_id=document_id,
            allowed_document_ids=allowed_document_ids,
        )

        # Avoid unnecessary Gemini embedding requests.
        if scope == []:

            return []

        try:

            query_vector = (
                self.embedding_service.embed_query(
                    query
                )
            )

        except Exception as error:

            logger.warning(
                "Query embedding failed: %s",
                type(error).__name__,
            )

            raise PgVectorStoreError(
                "Query embedding generation failed."
            ) from None

        search_options = {
            "query_vector": query_vector,
            "top_k": top_k,
            "document_id": document_id,
            "threshold": threshold,
        }

        if allowed_document_ids is not None:

            search_options["allowed_document_ids"] = scope

        return self.similarity_search_by_vector(
            **search_options
        )

    def get_document_chunks(
        self,
        document_id: str,
    ) -> list[Document]:

        try:

            with self.SessionLocal() as session:

                statement = (
                    select(DocumentChunk)
                    .where(
                        DocumentChunk.document_id
                        == document_id
                    )
                    .order_by(
                        DocumentChunk.chunk_index.asc()
                    )
                )

                chunks = session.scalars(
                    statement
                ).all()

                documents = []

                for chunk in chunks:

                    metadata = dict(
                        chunk.chunk_metadata or {}
                    )

                    metadata["document_id"] = (
                        chunk.document_id
                    )

                    metadata["chunk_id"] = chunk.id

                    metadata["chunk_index"] = (
                        chunk.chunk_index
                    )

                    documents.append(
                        Document(
                            page_content=chunk.content,
                            metadata=metadata,
                        )
                    )

                return documents

        except Exception as error:

            logger.warning(
                "Chunk retrieval failed: %s",
                type(error).__name__,
            )

            raise PgVectorStoreError(
                "Document chunk retrieval failed."
            ) from None

    def delete_document(
        self,
        document_id: str,
    ) -> int:

        try:

            with self.SessionLocal.begin() as session:

                result = session.execute(
                    delete(DocumentChunk).where(
                        DocumentChunk.document_id
                        == document_id
                    )
                )

                return result.rowcount

        except Exception as error:

            logger.warning(
                "Vector deletion failed: %s",
                type(error).__name__,
            )

            raise PgVectorStoreError(
                "Document vector deletion failed."
            ) from None

    def count(
        self,
        document_id: str | None = None,
    ) -> int:

        try:

            with self.SessionLocal() as session:

                statement = select(
                    func.count()
                ).select_from(
                    DocumentChunk
                )

                if document_id is not None:

                    statement = statement.where(
                        DocumentChunk.document_id
                        == document_id
                    )

                return int(
                    session.execute(
                        statement
                    ).scalar_one()
                )

        except Exception as error:

            logger.warning(
                "Vector count failed: %s",
                type(error).__name__,
            )

            raise PgVectorStoreError(
                "Vector count operation failed."
            ) from None

    def get_provider_name(self) -> str:

        return "pgvector"

    def close(self) -> None:

        if self._owns_engine:

            self.engine.dispose()


@lru_cache(maxsize=1)
def get_pgvector_store_service():

    return PgVectorStoreService()
