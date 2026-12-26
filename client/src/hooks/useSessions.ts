import {

  useQuery,
  useMutation,
  useQueryClient

} from "@tanstack/react-query"
import { toast } from "sonner"
import { chatService } from "@/services/chat.service"
import { getErrorMessage } from "@/services/api"
import { useAppStore } from "@/store/app.store"


// Session query keys

export const sessionKeys = {

  all: ["sessions"] as const,

  list: () =>
    [...sessionKeys.all, "list"] as const,

  history: (id: string) =>
    [...sessionKeys.all, "history", id] as const

}


// Get all sessions

export function useSessions() {

  return useQuery({

    queryKey: sessionKeys.list(),

    queryFn: chatService.getSessions

  })

}



// Get session history

export function useChatHistory(

  sessionId: string | null

) {

  return useQuery({

    queryKey: sessionKeys.history(
      sessionId ?? ""
    ),

    queryFn: () =>
      chatService.getHistory(sessionId!),

    enabled: Boolean(sessionId)

  })

}


// Create session

export function useCreateSession() {

  const queryClient = useQueryClient()

  return useMutation({

    mutationFn:
      chatService.createSession,

    onSuccess: async (data) => {

      useAppStore
        .getState()
        .setActiveSession(data.id)

      await queryClient.invalidateQueries({

        queryKey: sessionKeys.list()

      })

      toast.success(
        "New chat session created."
      )

    },

    onError: (error) => {

      toast.error(
        getErrorMessage(error)
      )

    }

  })

}


// Delete session

export function useDeleteSession() {

  const queryClient = useQueryClient()

  return useMutation({

    mutationFn:
      chatService.deleteSession,

    onSuccess: async (data) => {

      const store = useAppStore.getState()

      if (
        store.activeSessionId ===
        data.session_id
      ) {

        store.startNewChat()

      }

      queryClient.removeQueries({

        queryKey: sessionKeys.history(
          data.session_id
        ),

        exact: true

      })

      await queryClient.invalidateQueries({

        queryKey: sessionKeys.list()

      })

      toast.success(
        "Chat session deleted."
      )

    },

    onError: (error) => {

      toast.error(
        getErrorMessage(error)
      )

    }

  })

}