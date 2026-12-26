import {
  Workflow,
  Activity,
  GitBranch,
  Loader2,
  MessageSquare,
  AlertCircle,
  BookOpen
} from "lucide-react"

import { lazy, Suspense } from "react"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Separator } from "@/components/ui/separator"

import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger
} from "@/components/ui/tabs"

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from "@/components/ui/select"

import { useChatHistory } from "@/hooks/useSessions"

import { useAppStore } from "@/store/app.store"

import { getErrorMessage } from "@/services/api"

import {
  AgentMetrics
} from "@/components/agent/AgentMetrics"

import {
  ExecutionTrace
} from "@/components/agent/ExecutionTrace"

import {
  ComponentLoader
} from "@/components/shared/ComponentLoader"

import {
  ErrorBoundary
} from "@/components/shared/ErrorBoundary"

import {
  GroundingStatus
} from "@/components/agent/GroundingStatus"

import {
  QueryAnalysis
} from "@/components/agent/QueryAnalysis"

import {
  SourceCard
} from "@/components/chat/SourceCard"


export function AgentInspector() {

  // ==========================================
  // Zustand state
  // ==========================================

  const WorkflowGraph = lazy(() =>

  import("@/components/agent/WorkflowGraph")

    .then((module) => ({

      default: module.WorkflowGraph

    }))

  )

  const activeSessionId = useAppStore(

    (state) => state.activeSessionId

  )

  const selectedMessageId = useAppStore(

    (state) => state.selectedMessageId

  )

  const setSelectedMessage = useAppStore(

    (state) => state.setSelectedMessage

  )


  // ==========================================
  // Conversation history
  // ==========================================

  const history = useChatHistory(activeSessionId)

  const messages = history.data?.messages ?? []


  const assistantMessages = messages.filter(

    (message) => message.role === "assistant"

  )


  const latestAssistantMessage =

    assistantMessages.at(-1)


  const explicitlySelectedMessage =

    assistantMessages.find(

      (message) => message.id === selectedMessageId

    )


  const selectedMessage =

    explicitlySelectedMessage ??

    latestAssistantMessage


  // ==========================================
  // Find corresponding original question
  // ==========================================

  const messageIndex = selectedMessage

    ? messages.findIndex(

        (message) => message.id === selectedMessage.id

      )

    : -1


  const originalQuestion = messageIndex > 0

    ? messages

        .slice(0, messageIndex)

        .reverse()

        .find((message) => message.role === "user")

        ?.content ?? null

    : null


  // ==========================================
  // Render
  // ==========================================

  return (

    <aside className="flex h-full min-h-0 min-w-0 flex-col overflow-hidden bg-background">

      {/* Inspector header */}

      <div className="shrink-0 space-y-3 border-b p-4">

        <div className="flex items-center gap-3">

          <div className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-muted">

            <Workflow className="size-4" />

          </div>

          <div className="min-w-0 flex-1">

            <h2 className="text-sm font-semibold">

              Agent Inspector

            </h2>

            <p className="text-[11px] text-muted-foreground">

              LangGraph execution details

            </p>

          </div>

        </div>


        {selectedMessage && (

          <div className="flex items-center justify-between gap-2">

            <span className="text-[11px] text-muted-foreground">

              Agent status

            </span>

            <Badge

              variant={

                selectedMessage.status === "error"

                  ? "destructive"

                  : "secondary"

              }

              className="text-[10px] capitalize"

            >

              {selectedMessage.status}

            </Badge>

          </div>

        )}

      </div>


      {/* Inspector tabs */}

      <Tabs

        defaultValue="execution"

        className="flex min-h-0 flex-1 flex-col gap-0"

      >

        <div className="shrink-0 p-3">

          <TabsList className="grid w-full grid-cols-2">

            <TabsTrigger

              value="execution"

              className="gap-1.5 text-xs"

            >

              <Activity className="size-3.5" />

              Execution

            </TabsTrigger>

            <TabsTrigger

              value="workflow"

              className="gap-1.5 text-xs"

            >

              <GitBranch className="size-3.5" />

              Workflow

            </TabsTrigger>

          </TabsList>

        </div>


        {/* Execution tab */}

        <TabsContent

          value="execution"

          className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-3 pb-4"

        >

          {history.isLoading ? (

            <div className="flex min-h-48 flex-col items-center justify-center gap-3">

              <Loader2 className="size-6 animate-spin text-muted-foreground" />

              <p className="text-xs text-muted-foreground">

                Loading execution details...

              </p>

            </div>

          ) : history.isError ? (

            <div className="space-y-3 rounded-lg border p-4">

              <AlertCircle className="size-5 text-destructive" />

              <p className="wrap-break-word text-xs text-muted-foreground">

                {getErrorMessage(history.error)}

              </p>

              <Button

                variant="outline"

                size="sm"

                onClick={() => history.refetch()}

              >

                Try again

              </Button>

            </div>

          ) : !selectedMessage ? (

            /* Empty inspector */

            <div className="flex min-h-64 flex-col items-center justify-center gap-3 px-4 text-center">

              <div className="flex size-14 items-center justify-center rounded-xl bg-muted">

                <Workflow className="size-7 text-muted-foreground" />

              </div>

              <h3 className="text-sm font-semibold">

                No execution selected

              </h3>

              <p className="text-xs leading-relaxed text-muted-foreground">

                Ask a question in the chat to view agent metrics,

                retrieval retries, grounding verification and

                execution details.

              </p>

            </div>

          ) : (

            <div className="space-y-5">


              {/* Select assistant response */}

              <div className="space-y-2">

                <div className="flex items-center gap-2">

                  <MessageSquare className="size-3.5 text-muted-foreground" />

                  <p className="text-xs font-medium">

                    Inspect response

                  </p>

                </div>

                <Select

                  value={

                    explicitlySelectedMessage

                      ? String(explicitlySelectedMessage.id)

                      : "latest"

                  }

                  onValueChange={(value) => {

                    setSelectedMessage(

                      value === "latest"

                        ? null

                        : Number(value)

                    )

                  }}

                >

                  <SelectTrigger

                    aria-label="Select assistant response"

                    className="w-full min-w-0 text-xs"

                  >

                    <SelectValue />

                  </SelectTrigger>

                  <SelectContent>

                    <SelectItem value="latest">

                      Latest response

                    </SelectItem>

                    {assistantMessages.map((message, index) => (

                      <SelectItem

                        key={message.id}

                        value={String(message.id)}

                      >

                        Response {index + 1} — {message.content

                          .replace(/\s+/g, " ")

                          .slice(0, 35)}

                      </SelectItem>

                    ))}

                  </SelectContent>

                </Select>

              </div>


              {/* Execution metrics */}

              <AgentMetrics

                message={selectedMessage}

              />


              {/* Grounding verification */}

              <GroundingStatus

                message={selectedMessage}

              />


              {/* Query rewriting analysis */}

              <QueryAnalysis

                originalQuestion={originalQuestion}

                finalQuery={selectedMessage.final_query}

                retrievalRetries={selectedMessage.retrieval_retries}

              />


              <Separator />


              {/* Execution timeline */}

              <ExecutionTrace

                key={selectedMessage.id}

                trace={selectedMessage.execution_trace ?? []}

              />


              {/* Retrieved source citations */}

              {selectedMessage.sources?.length > 0 && (

                <>

                  <Separator />

                  <div className="space-y-3">

                    <div className="flex items-center gap-2">

                      <BookOpen className="size-4 text-muted-foreground" />

                      <h3 className="text-xs font-semibold">

                        Cited sources ({selectedMessage.sources.length})

                      </h3>

                    </div>

                    {selectedMessage.sources.map((source, index) => (

                      <SourceCard

                        key={`${source.source_id}-${index}`}

                        source={source}

                      />

                    ))}

                  </div>

                </>

              )}

            </div>

          )}

        </TabsContent>


        {/* Workflow tab */}

        <TabsContent

  value="workflow"

  className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-3 pb-4"

>

  <ErrorBoundary title="Unable to display workflow">

    <Suspense

      fallback={

        <ComponentLoader

          message="Loading workflow visualization..."

        />

      }

    >

      <WorkflowGraph />

    </Suspense>

  </ErrorBoundary>

</TabsContent>

      </Tabs>


      {/* Inspector footer */}

      <div className="shrink-0 border-t px-3 py-2">

        <p className="text-[10px] leading-relaxed text-muted-foreground">

          Execution details are recorded by the agent after

          processing each request.

        </p>

      </div>

    </aside>

  )

}