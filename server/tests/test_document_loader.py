from app.services.document_loader import DocumentLoader


def test_document_loader():

    file_path = "storage/uploads/sample.pdf"

    documents = DocumentLoader.load_document(file_path)

    print("=" * 50)
    print("DOCUMENT LOADING SUCCESSFUL")
    print("=" * 50)

    print(f"Total documents: {len(documents)}")

    for index, document in enumerate(documents, start=1):

        print(f"\nDocument {index}")

        print("\nMetadata:")
        print(document.metadata)

        print("\nContent:")
        print(document.page_content)

        print("\nTotal characters:")
        print(len(document.page_content))

        print("-" * 50)


if __name__ == "__main__":
    test_document_loader()