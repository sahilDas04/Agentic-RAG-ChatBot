from pathlib import Path
import pymupdf
from langchain_core.documents import Document

class DocumentLoader:
    SUPPORTED_EXTENSIONS = {".pdf", ".txt"}

    @staticmethod
    def load_pdf(file_path: Path) -> list[Document]:
        documents = []

        with pymupdf.open(str(file_path)) as pdf:
            for page_number, page in enumerate(pdf, start=1):
                text = page.get_text().strip()

                if not text:
                    continue

                document = Document(
                    page_content=text,
                    metadata={
                        "source": file_path.name,
                        "page": page_number,
                        "file_type": "pdf"
                    }
                )

                documents.append(document)

            return documents

    @staticmethod
    def load_txt(file_path: Path) -> list[Document]:
        text = file_path.read_text(
            encoding='utf-8-sig'
        ).strip()

        if not text:
            return []

        document = Document(
            page_content=text,
            metadata={
                "source": file_path.name,
                "page": 1,
                "file_type": "txt"
            }
        )

        return [document]

    @classmethod
    def load_document(cls, file_path: str | Path) -> list[Document]:
        file_path = Path(file_path)

        # Whether the file exists or not
        if not file_path.is_file():
            raise FileNotFoundError(
                f"File not found: {file_path}"
            )

        # File Extension
        extension = file_path.suffix.lower()

        # Validate file format
        if extension not in cls.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file format: {extension}"
            )

        # Load document
        if extension == ".pdf":
            documents = cls.load_pdf(file_path)

        else:
            documents = cls.load_txt(file_path)

        # Validate extracted content
        if not documents:
            raise ValueError(
                "No readable text found in the document."
            )

        return documents