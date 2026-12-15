from app.services.document_loader import DocumentLoader
from app.services.text_splitter import TextSplitter


def test_text_splitter():

    file_path = "storage/uploads/sample.txt"

    # Step 1: Load document
    documents = DocumentLoader.load_document(file_path)

    print("=" * 60)
    print("DOCUMENT LOADING")
    print("=" * 60)

    print(f"Total documents: {len(documents)}")

    total_characters = sum(
        len(doc.page_content) for doc in documents
    )

    print(f"Total characters: {total_characters}")

    # Step 2: Initialize text splitter
    text_splitter = TextSplitter()

    # Step 3: Generate chunks
    chunks = text_splitter.split_document(documents)

    print("\n" + "=" * 60)
    print("TEXT CHUNKING SUCCESSFUL")
    print("=" * 60)

    print(f"Total chunks generated: {len(chunks)}")

    # Step 4: Display chunks
    for index, chunk in enumerate(chunks, start=1):

        print(f"\nCHUNK {index}")

        print("-" * 60)

        print("Metadata:")

        for key, value in chunk.metadata.items():
            print(f"{key}: {value}")

        print("\nContent:")

        print(chunk.page_content)

        print("-" * 60)

    # Step 5: Validate chunks
    chunk_ids = [
        chunk.metadata["chunk_id"]
        for chunk in chunks
    ]

    assert len(chunk_ids) == len(set(chunk_ids))

    assert all(
        chunk.page_content.strip()
        for chunk in chunks
    )

    print("\nAll validation checks passed!")

    


if __name__ == "__main__":
    test_text_splitter()
