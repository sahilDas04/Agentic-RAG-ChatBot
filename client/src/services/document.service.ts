import api from "@/services/api"
import type {
  DocumentResponse,
  UploadResponse,
  DocumentDeleteResponse
} from "@/types/document"


export const documentService = {

  // Upload document

  async uploadDocument(

    file: File,

    onProgress?: (progress: number) => void

  ): Promise<UploadResponse> {

    const formData = new FormData()

    formData.append("file", file)

    const response =
      await api.post<UploadResponse>(
        "/api/upload",
        formData,
        {

          onUploadProgress: (event) => {

            if (event.total) {

              const progress = Math.round(
                (event.loaded * 100) /
                event.total
              )

              onProgress?.(progress)

            }

          }

        }
      )

    return response.data

  },


  // Get all documents

  async getDocuments():
    Promise<DocumentResponse[]> {

    const response =
      await api.get<DocumentResponse[]>(
        "/api/documents"
      )

    return response.data

  },


  // Get single document

  async getDocument(

    documentId: string

  ): Promise<DocumentResponse> {

    const response =
      await api.get<DocumentResponse>(
        `/api/documents/${documentId}`
      )

    return response.data

  },


  // Delete document

  async deleteDocument(

    documentId: string

  ): Promise<DocumentDeleteResponse> {

    const response =
      await api.delete<DocumentDeleteResponse>(
        `/api/documents/${documentId}`
      )

    return response.data

  }

}