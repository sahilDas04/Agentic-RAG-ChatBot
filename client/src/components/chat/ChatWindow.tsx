import {
  useEffect,
  useRef,
  useState
} from "react"

import { useIsMutating } from "@tanstack/react-query"

import {
  AlertCircle,
  RefreshCw,
  UserRound
} from "lucide-react"

import { Button } from "@/components/ui/button"

import {
  EmptyState
} from "@/components/chat/EmptyState"

import {
  ChatMessage
} from "@/components/chat/ChatMessage"

import {
  ChatInput
} from "@/components/chat/ChatInput"

import {
  TypingIndicator
} from "@/components/chat/TypingIndicator"

import {
  LoadingSpinner
} from "@/components/shared/LoadingSpinner"

import { useChatHistory } from "@/hooks/useSessions"
import { useSendMessage } from "@/hooks/useChat"

import { useAppStore } from "@/store/app.store"

import { getErrorMessage } from "@/services/api"


export function ChatWindow() {

  // ==========================================
  // Local state
  // ==========================================

  const [drafts, setDrafts] =
    useState<Record<string, string>>({})

  const bottomRef =
    useRef<HTMLDivElement>(null)


  // ==========================================
  // Zustand state
  // ==========================================

  const activeSessionId = useAppStore(
    (state) => state.activeSessionId
  )

  const selectedDocumentId = useAppStore(
    (state) => state.selectedDocumentId
  )


  // Separate draft for each conversation

  const draftKey =
    activeSessionId ?? "new-chat"

  const question =
    drafts[draftKey] ?? ""


  // ==========================================
  // TanStack Query
  // ==========================================

  const history =
    useChatHistory(activeSessionId)

  const sendMessage =
    useSendMessage()

  const pendingMutations =
    useIsMutating()

  const messages =
    history.data?.messages


  const requestSessionId =
    sendMessage.variables?.session_id ?? null


  const isCurrentRequest =

    sendMessage.isPending &&

    requestSessionId === activeSessionId


  const isCurrentError =

    sendMessage.isError &&

    requestSessionId === activeSessionId


  const pendingQuestion =
    sendMessage.variables?.question


  // ==========================================
  // Update draft
  // ==========================================

  function updateQuestion(value: string) {

    setDrafts((previous) => ({

      ...previous,

      [draftKey]: value

    }))

  }


  // ==========================================
  // Automatically scroll to latest message
  // ==========================================

  useEffect(() => {

    bottomRef.current?.scrollIntoView({

      behavior: "auto",

      block: "end"

    })

  }, [

    messages,

    isCurrentRequest,

    activeSessionId

  ])


  // ==========================================
  // Send message
  // ==========================================

  function handleSend() {

    const text = question.trim()

    if (

      !text ||

      pendingMutations > 0 ||

      sendMessage.isPending

    ) return


    const submittedDraftKey = draftKey


    sendMessage.mutate(

      {

        question: text,

        session_id: activeSessionId,

        document_id: selectedDocumentId

      },

      {

        onSuccess: () => {

          setDrafts((previous) => {

            const updated = { ...previous }

            delete updated[submittedDraftKey]

            return updated

          })

        }

      }

    )

  }


  // Avoid displaying the pending user message
  // twice if it is already present in history.

  const latestMessage =
    messages?.at(-1)

  const pendingAlreadyInHistory =

    latestMessage?.role === "user" &&

    latestMessage.content === pendingQuestion


  // ==========================================
  // Render
  // ==========================================

  return (

    <section className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden bg-background">

      {/* Conversation scroll area */}

      <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain">

        {/* Loading history */}

        {history.isLoading ? (

          <LoadingSpinner

            message="Loading conversation..."

            className="min-h-full"

          />

        ) : history.isError ? (

          /* History loading error */

          <div className="flex min-h-full flex-col items-center justify-center gap-4 p-6 text-center">

            <AlertCircle className="size-10 text-muted-foreground" />

            <div className="space-y-2">

              <h3 className="text-sm font-semibold">

                Unable to load conversation

              </h3>

              <p className="text-xs text-muted-foreground">

                {getErrorMessage(history.error)}

              </p>

            </div>

            <Button

              variant="outline"

              size="sm"

              onClick={() => history.refetch()}

            >

              <RefreshCw className="size-4" />

              Try again

            </Button>

          </div>

        ) : !messages?.length &&
            !isCurrentRequest &&
            !isCurrentError ? (

          /* Empty conversation */

          <EmptyState

            onSuggestion={updateQuestion}

          />

        ) : (

          /* Conversation messages */

          <div className="mx-auto w-full max-w-3xl space-y-8 px-4 py-6 sm:px-6 sm:py-8">

            {messages?.map((message) => (

              <ChatMessage

                key={message.id}

                message={message}

              />

            ))}


            {/* Pending user message */}

            {isCurrentRequest &&
              !pendingAlreadyInHistory && (

                <div className="flex flex-row-reverse items-start gap-3">

                  <div className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-muted">

                    <UserRound className="size-4" />

                  </div>

                  <div className="max-w-[85%] space-y-2 rounded-2xl bg-muted px-4 py-3">

                    <p className="text-xs font-semibold">

                      You

                    </p>

                    <p className="whitespace-pre-wrap wrap-break-word text-sm leading-7">

                      {pendingQuestion}

                    </p>

                  </div>

                </div>

            )}


            {/* Agent processing */}

            {isCurrentRequest && (

              <TypingIndicator />

            )}


            {/* Request error */}

            {isCurrentError && (

              <div

                role="alert"

                className="space-y-3 rounded-xl border bg-muted/30 p-4"

              >

                <div className="flex items-center gap-2">

                  <AlertCircle className="size-4 text-destructive" />

                  <h3 className="text-sm font-medium">

                    Unable to complete the request

                  </h3>

                </div>

                <p className="text-xs leading-relaxed text-muted-foreground">

                  {getErrorMessage(sendMessage.error)}

                </p>

                <p className="text-xs text-muted-foreground">

                  Your question is preserved in the input.
                  Check the conversation before sending it again.

                </p>

                <Button

                  variant="outline"

                  size="sm"

                  onClick={() => sendMessage.reset()}

                >

                  Dismiss

                </Button>

              </div>

            )}


            {/* Scroll anchor */}

            <div ref={bottomRef} />

          </div>

        )}

      </div>


      {/* Chat composer */}

      <ChatInput

        value={question}

        onChange={updateQuestion}

        onSend={handleSend}

        isPending={sendMessage.isPending}

        disabled={
          pendingMutations > 0 ||
          history.isLoading ||
          history.isError
        }

      />

    </section>

  )

}