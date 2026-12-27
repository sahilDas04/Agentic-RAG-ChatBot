import {
  useQuery,
  useMutation,
  useQueryClient

} from "@tanstack/react-query"
import { toast } from "sonner"
import { documentService } from "@/services/document.service"
import { getErrorMessage } from "@/services/api"
import { useAppStore } from "@/store/app.store"


// Query keys

export const documentKeys = {

  all: ["documents"] as const,

  list: () =>
    [...documentKeys.all, "list"] as const,

  detail: (id: string) =>
    [...documentKeys.all, "detail", id] as const

}


// Get all documents

export function useDocuments() {

  return useQuery({

    queryKey: documentKeys.list(),

    queryFn: documentService.getDocuments

  })

}


// Get single document

export function useDocument(

  documentId: string | null

) {

  return useQuery({

    queryKey: documentKeys.detail(
      documentId ?? ""
    ),

    queryFn: () =>
      documentService.getDocument(documentId!),

    enabled: Boolean(documentId)

  })

}


// Upload document

interface UploadVariables {

  file: File

  onProgress?: (progress: number) => void

}


export function useUploadDocument() {

  const queryClient = useQueryClient()

  return useMutation({

    mutationFn: ({
      file,
      onProgress
    }: UploadVariables) =>

      documentService.uploadDocument(
        file,
        onProgress
      ),

    onSuccess: async (data) => {

      await queryClient.invalidateQueries({

        queryKey: documentKeys.all

      })

      toast.success(
        `${data.document.file_name} uploaded successfully.`
      )

    },

    onError: (error) => {

      toast.error(
        getErrorMessage(error)
      )

    }

  })

}


// Delete document

export function useDeleteDocument() {

  const queryClient = useQueryClient()

  return useMutation({

    mutationFn:
      documentService.deleteDocument,

    onSuccess: async (data) => {

      const store = useAppStore.getState()

      if (
        store.selectedDocumentId ===
        data.document_id
      ) {

        store.setSelectedDocument(null)

      }

      queryClient.removeQueries({

        queryKey: documentKeys.detail(
          data.document_id
        ),

        exact: true

      })

      await Promise.all([

        queryClient.invalidateQueries({

          queryKey: documentKeys.all

        }),

        queryClient.invalidateQueries({

          queryKey: ["sessions"]

        })

      ])

      toast.success(
        "Document deleted successfully."
      )

    },

    onError: (error) => {

      toast.error(
        getErrorMessage(error)
      )

    }

  })

}