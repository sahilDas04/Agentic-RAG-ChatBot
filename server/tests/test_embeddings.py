import numpy as np

from app.services.document_loader import DocumentLoader
from app.services.text_splitter import TextSplitter
from app.services.embeddings import get_embedding_service


def test_embeddings():

    # Step 1: Load document
    documents = DocumentLoader.load_document(
        "storage/uploads/sample.txt"
    )

    # Step 2: Generate chunks
    splitter = TextSplitter()
    chunks = splitter.split_document(documents)

    # Step 3: Initialize embedding service
    embedding_service = get_embedding_service()

    print("=" * 60)
    print("EMBEDDING MODEL INITIALIZED")
    print("=" * 60)

    print("Device:", embedding_service.device)
    print("Total chunks:", len(chunks))

    # Step 4: Extract chunk text
    texts = [
        chunk.page_content
        for chunk in chunks
    ]

    # Step 5: Generate document embeddings
    embeddings = embedding_service.embed_documents(
        texts
    )

    print("\nDOCUMENT EMBEDDINGS")

    print("Total embeddings:", len(embeddings))

    print(
        "Embedding dimensions:",
        len(embeddings[0])
    )

    print("\nFirst 10 embedding values:")

    print(embeddings[0][:10])

    # Step 6: Generate query embedding
    query = "What is supervised learning?"

    query_embedding = embedding_service.embed_query(
        query
    )

    print("\nQUERY EMBEDDING")
    print("Query:", query)

    print(
        "Query dimensions:",
        len(query_embedding)
    )

    # Step 7: Calculate cosine similarity
    similarities = np.dot(
        np.array(embeddings),
        np.array(query_embedding)
    )

    print("\nCOSINE SIMILARITY")

    for index, score in enumerate(similarities):

        print(
            f"Chunk {index + 1}: {score:.4f}"
        )

    # Step 8: Validate embeddings
    assert len(embeddings) == len(chunks)

    assert all(
        len(vector) == 384
        for vector in embeddings
    )

    assert len(query_embedding) == 384

    assert np.isclose(
        np.linalg.norm(query_embedding),
        1.0,
        atol=1e-5
    )

    assert np.allclose(
        np.linalg.norm(embeddings, axis=1),
        1.0,
        atol=1e-5
    )

    print("\nAll validation checks passed!")


if __name__ == "__main__":
    test_embeddings()