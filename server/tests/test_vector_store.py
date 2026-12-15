from uuid import uuid4

from app.services.document_loader import DocumentLoader
from app.services.text_splitter import TextSplitter
from app.services.vector_store import VectorStoreService


def test_vector_store():

    print("=" * 60)
    print("CHROMADB VECTOR DATABASE TEST")
    print("=" * 60)

    # Step 1: Load document
    documents = DocumentLoader.load_document(
        "storage/uploads/sample.txt"
    )

    print("\nDocuments loaded:", len(documents))

    # Step 2: Generate chunks
    document_id = str(uuid4())

    splitter = TextSplitter()

    chunks = splitter.split_document(
        documents=documents,
        document_id=document_id
    )

    print("Document ID:", document_id)
    print("Total chunks:", len(chunks))

    # Step 3: Initialize isolated test collection
    vector_store = VectorStoreService(
        persist_directory="storage/chroma_test",
        collection_name="agentic_rag_test"
    )

    initial_count = vector_store.count()

    print("\nInitial database count:", initial_count)

    # Step 4: Store document chunks
    stored_ids = vector_store.add_documents(chunks)

    print("\nDOCUMENT STORAGE SUCCESSFUL")
    print("Stored chunks:", len(stored_ids))

    print("Database count:", vector_store.count())

    assert len(stored_ids) == len(chunks)

    assert vector_store.count() == (
        initial_count + len(chunks)
    )

    # Step 5: Perform similarity search
    query = "What is Random Forest?"

    results = vector_store.similarity_search_with_score(
        query=query,
        k=3,
        document_id=document_id
    )

    print("\n" + "=" * 60)
    print("SIMILARITY SEARCH RESULTS")
    print("=" * 60)

    print("Query:", query)

    assert results, "No search results found."

    for rank, (document, distance) in enumerate(
        results,
        start=1
    ):

        print(f"\nResult {rank}")

        print(f"Cosine distance: {distance:.4f}")

        print(
            f"Cosine similarity: {1 - distance:.4f}"
        )

        print("Source:", document.metadata["source"])
        print("Page:", document.metadata["page"])

        print(
            "Chunk ID:",
            document.metadata["chunk_id"]
        )

        print("\nContent:")
        print(document.page_content)

        print("-" * 60)

        assert (
            document.metadata["document_id"]
            == document_id
        )

    # Step 6: Retrieve document chunks
    stored_chunks = vector_store.get_document_chunks(
        document_id
    )

    assert len(stored_chunks["ids"]) == len(chunks)

    print("\nDocument chunk retrieval successful!")

    # Step 7: Reopen persistent database
    reopened_store = VectorStoreService(
        persist_directory="storage/chroma_test",
        collection_name="agentic_rag_test"
    )

    assert reopened_store.count() == (
        initial_count + len(chunks)
    )

    print("Database reopening test passed!")

    # Step 8: Test document deletion
    deleted_count = reopened_store.delete_document(
        document_id
    )

    print("\nDOCUMENT DELETION TEST")
    print("Deleted chunks:", deleted_count)

    print(
        "Remaining chunks:",
        reopened_store.count()
    )

    assert deleted_count == len(chunks)

    assert reopened_store.count() == initial_count

    assert not reopened_store.get_document_chunks(
        document_id
    )["ids"]

    print("\nAll validation checks passed!")


if __name__ == "__main__":
    test_vector_store()