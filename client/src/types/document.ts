export type DocumentType = "pdf" | "txt"

export type DocumentStatus =
  | "ready"
  | "deleting"


// Document metadata
export interface DocumentResponse {

  id: string
  file_name: string
  file_type: DocumentType
  file_size: number
  total_chunks: number
  status: DocumentStatus
  created_at: string

}


// Upload response
export interface UploadResponse {

  message: string
  document: DocumentResponse

}


// Delete response
export interface DocumentDeleteResponse {

  message: string
  document_id: string
  deleted_chunks: number

}