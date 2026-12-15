from uuid import uuid4

from app.services.document_loader import DocumentLoader
from app.services.text_splitter import TextSplitter
from app.services.vector_store import get_vector_store_service


def test_ingestion():

    file_path = "storage/uploads/sample.pdf"

    document_id = str(uuid4())

    # Load PDF
    documents = DocumentLoader.load_document(file_path)

    # Generate chunks
    splitter = TextSplitter()

    chunks = splitter.split_document(
        documents=documents,
        document_id=document_id
    )

    # Initialize main vector database
    vector_store = get_vector_store_service()

    # Store chunks permanently
    stored_ids = vector_store.add_documents(chunks)

    print("=" * 60)
    print("DOCUMENT INGESTION SUCCESSFUL")
    print("=" * 60)

    print("Document ID:", document_id)
    print("File:", file_path)
    print("Pages with text:", len(documents))
    print("Chunks stored:", len(stored_ids))
    print("Total database chunks:", vector_store.count())

    print("\nDocument stored successfully!")


if __name__ == "__main__":
    test_ingestion()