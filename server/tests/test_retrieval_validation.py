from uuid import uuid4

from langchain_core.documents import Document

from app.services.text_splitter import TextSplitter
from app.services.vector_store import VectorStoreService
from app.services.retriever import RetrieverService


def test_retrieval_validation():

    vector_store = VectorStoreService(
        persist_directory="storage/chroma_test",
        collection_name="agentic_rag_test"
    )

    retriever = RetrieverService(
        vector_store=vector_store
    )

    document_id = str(uuid4())

    documents = [
        Document(
            page_content=(
                "Random Forest is an ensemble learning "
                "algorithm that combines decision trees."
            ),
            metadata={
                "source": "machine_learning.txt",
                "page": 1,
                "file_type": "txt"
            }
        ),
        Document(
            page_content=(
                "Supervised learning uses labelled "
                "datasets to train machine learning models."
            ),
            metadata={
                "source": "machine_learning.txt",
                "page": 1,
                "file_type": "txt"
            }
        ),
        Document(
            page_content=(
                "Cricket is an outdoor sport played "
                "between two teams."
            ),
            metadata={
                "source": "machine_learning.txt",
                "page": 1,
                "file_type": "txt"
            }
        )
    ]

    chunks = TextSplitter().split_document(
        documents=documents,
        document_id=document_id
    )

    try:

        vector_store.add_documents(chunks)

        # Test 1: Relevant retrieval
        result = retriever.retrieve_context(
            query="What is Random Forest?",
            document_id=document_id,
            similarity_threshold=0.30
        )

        assert result["has_context"]

        assert "Random Forest" in (
            result["chunks"][0]["content"]
        )

        print("Test 1: Relevant retrieval passed!")

        # Test 2: Similarity threshold
        assert all(
            chunk["similarity"] >= 0.30
            for chunk in result["chunks"]
        )

        print("Test 2: Threshold filtering passed!")

        # Test 3: Ranking
        scores = [
            chunk["similarity"]
            for chunk in result["chunks"]
        ]

        assert scores == sorted(
            scores,
            reverse=True
        )

        print("Test 3: Ranking passed!")

        # Test 4: Document filtering
        assert all(
            chunk["metadata"]["document_id"] == document_id
            for chunk in result["chunks"]
        )

        print("Test 4: Document filtering passed!")

        # Test 5: Source citations
        assert len(result["sources"]) == len(
            result["chunks"]
        )

        assert "[Source 1]" in result["context"]

        print("Test 5: Context and citations passed!")

        # Test 6: Missing document
        empty_result = retriever.retrieve_context(
            query="What is Random Forest?",
            document_id=str(uuid4())
        )

        assert not empty_result["has_context"]
        assert empty_result["context"] == ""
        assert empty_result["sources"] == []

        print("Test 6: Empty retrieval passed!")

        # Test 7: Invalid query
        try:
            retriever.retrieve("   ")

        except ValueError:
            print("Test 7: Query validation passed!")

        else:
            raise AssertionError(
                "Empty query was not rejected."
            )

        print("\nAll validation checks passed!")

    finally:

        # Remove only our temporary test document
        deleted = vector_store.delete_document(
            document_id
        )

        print("Temporary chunks deleted:", deleted)


if __name__ == "__main__":
    test_retrieval_validation()