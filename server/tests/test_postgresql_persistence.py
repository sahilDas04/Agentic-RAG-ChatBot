from uuid import uuid4
from sqlalchemy import delete
from sqlalchemy.orm import Session
from app.database.engine_factory import (
    create_database_engine,
)
from app.database.models import DocumentModel
from app.database.vector_models import DocumentChunk

def test_committed_document_and_vector_persistence():

    document_id = str(uuid4())

    chunk_id = str(uuid4())

    engine = create_database_engine("postgresql")

    try:

        # Write and commit permanent records.

        with Session(engine) as session:

            document = DocumentModel(
                id=document_id,

                file_name="persistence-test.txt",

                file_path=(
                    f"integration-tests/{document_id}.txt"
                ),

                file_type="txt",

                file_size=100,

                total_chunks=1,

                status="ready",
            )

            session.add(document)

            session.flush()

            chunk = DocumentChunk(
                id=chunk_id,

                document_id=document_id,

                chunk_index=0,

                content="Persistence validation content.",

                chunk_metadata={"page": 1},

                embedding=[1.0] + [0.0] * 767,
            )

            session.add(chunk)

            session.commit()

        # Close pooled connections.

        engine.dispose()

        # Read using a new database connection.

        with Session(engine) as session:

            document = session.get(
                DocumentModel,
                document_id,
            )

            chunk = session.get(
                DocumentChunk,
                chunk_id,
            )

            assert document is not None

            assert chunk is not None

            assert len(chunk.embedding) == 768

            assert chunk.document_id == document_id

    finally:

        # Delete only the synthetic test document.
        # Its vector chunk is removed by CASCADE.

        try:

            with Session(engine) as session:

                session.execute(
                    delete(DocumentModel).where(
                        DocumentModel.id == document_id
                    )
                )

                session.commit()

        finally:

            engine.dispose()
