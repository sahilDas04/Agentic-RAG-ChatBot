from uuid import uuid4
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.config import settings

class TextSplitter:
    def __init__(self):
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
            separators=[
                "\n\n",
                "\n",
                " ",
                ""
            ],
            add_start_index=True
        )

    def split_document(self, documents: list[Document], document_id: str | None = None) -> list[Document]:
        if not documents:
            raise ValueError("No document provided.")

        # Generating a unique document id
        document_id = document_id or str(uuid4())

        # Split documents into smaller chunks
        chunks = self.splitter.split_documents(documents)

        # Remove empty chunks
        chunks = [
            chunk for chunk in chunks
            if chunk.page_content.strip()
        ]

        if not chunks:
            raise ValueError("No valid chunk ganarated...")

        # Add chunk metadata
        for index, chunk in enumerate(chunks):
            chunk.metadata.update({
                "document_id": document_id,
                "chunk_id": f"{document_id}_{index}",
                "chunk_index": index,
                "chunk_size": len(chunk.page_content),
                "total_chunks": len(chunks)
            })

        return chunks