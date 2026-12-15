from datetime import datetime
from pydantic import BaseModel, ConfigDict


class DocumentResponse(BaseModel):

    id: str
    file_name: str
    file_type: str
    file_size: int
    total_chunks: int
    status: str
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class UploadResponse(BaseModel):

    message: str
    document: DocumentResponse


class DocumentDeleteResponse(BaseModel):

    message: str
    document_id: str
    deleted_chunks: int