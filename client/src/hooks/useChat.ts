import {

  useQuery,
  useMutation,
  useQueryClient

} from "@tanstack/react-query"
import { toast } from "sonner"
import { chatService } from "@/services/chat.service"
import { getErrorMessage } from "@/services/api"
import { useAppStore } from "@/store/app.store"
import { sessionKeys } from "@/hooks/useSessions"


// Send message to Agentic RAG

export function useSendMessage() {

  const queryClient = useQueryClient()

  return useMutation({

    mutationFn:
      chatService.sendMessage,

    onSuccess: async (data, variables) => {

      const store = useAppStore.getState()

      // Select the returned session only if
      // the user is still in the original chat.

      if (
        store.activeSessionId ===
        (variables.session_id ?? null)
      ) {

        store.setActiveSession(
          data.session_id
        )

      }

      // Refresh session list and chat history
      await Promise.all([

        queryClient.invalidateQueries({

          queryKey: sessionKeys.list()

        }),

        queryClient.invalidateQueries({

          queryKey: sessionKeys.history(
            data.session_id
          )

        })

      ])

      // Agent returned an internal error
      if (data.status === "error") {

        toast.error(
          "The agent encountered an error."
        )

      }

      // Agent could not verify an answer
      else if (data.status === "fallback") {

        toast.warning(
          "The agent could not produce a verified answer."
        )

      }

    },

    onError: (error) => {

      toast.error(
        getErrorMessage(error)
      )

    }

  })

}


// Get LangGraph Mermaid workflow

export function useWorkflow() {

  return useQuery({

    queryKey: ["agent-workflow"],

    queryFn: chatService.getWorkflow,

    staleTime: Infinity

  })

}