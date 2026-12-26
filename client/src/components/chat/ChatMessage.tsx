import { memo, useState } from "react"

import {
  Bot,
  UserRound,
  BookOpen,
  ChevronDown,
  Clock,
  ShieldCheck,
  AlertCircle
} from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"

import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger
} from "@/components/ui/collapsible"

import {
  MarkdownRenderer
} from "@/components/chat/MarkdownRenderer"

import {
  SourceCard
} from "@/components/chat/SourceCard"

import {
  MessageActions
} from "@/components/chat/MessageActions"

import { useAppStore } from "@/store/app.store"

import type { MessageResponse } from "@/types/chat"

import { cn } from "@/lib/utils"


interface ChatMessageProps {

  message: MessageResponse

}


export const ChatMessage = memo(function ChatMessage({
  message
}: ChatMessageProps) {

  const [sourcesOpen, setSourcesOpen] =
    useState(true)

  // Subscribe only to this message's selection status
  const isSelected = useAppStore(
    (state) => state.selectedMessageId === message.id
  )

  const setSelectedMessage = useAppStore(
    (state) => state.setSelectedMessage
  )

  const setInspectorOpen = useAppStore(
    (state) => state.setInspectorOpen
  )


  const isAssistant =
    message.role === "assistant"

  const sources =
    message.sources ?? []


  function handleInspect() {

    setSelectedMessage(message.id)

    setInspectorOpen(true)

  }


  return (

    <article

      className={cn(

        "flex min-w-0 items-start gap-3",

        !isAssistant && "flex-row-reverse"

      )}

    >

      {/* Message avatar */}

      <div

        className={cn(

          "flex size-8 shrink-0 items-center justify-center rounded-lg",

          isAssistant
            ? "bg-primary text-primary-foreground"
            : "bg-muted text-muted-foreground"

        )}

      >

        {isAssistant

          ? <Bot className="size-4" />

          : <UserRound className="size-4" />

        }

      </div>


      {/* Message content */}

      <div

        className={cn(

          "min-w-0 space-y-3",

          isAssistant

            ? "flex-1"

            : "max-w-[85%] rounded-2xl bg-muted px-4 py-3"

        )}

      >

        {/* Message author */}

        <div className="flex flex-wrap items-center gap-2">

          <span className="text-xs font-semibold">

            {isAssistant ? "Agentic RAG" : "You"}

          </span>

          {isAssistant &&
            message.status === "success" &&
            message.grounded && (

              <Badge

                variant="secondary"

                className="gap-1 text-[10px]"

              >

                <ShieldCheck className="size-3" />

                Grounded

              </Badge>

          )}

        </div>


        {/* Agent error or fallback status */}

        {isAssistant &&
          message.status !== "success" && (

            <div className="flex items-start gap-2 rounded-lg border bg-muted/40 p-3">

              <AlertCircle className="mt-0.5 size-4 shrink-0 text-muted-foreground" />

              <div className="space-y-1">

                <p className="text-xs font-medium">

                  {message.status === "fallback"

                    ? "Unable to verify an answer"

                    : "Agent execution error"

                  }

                </p>

                <p className="text-xs text-muted-foreground">

                  {message.status === "fallback"

                    ? "Try rephrasing your question or selecting a more relevant document."

                    : "The agent encountered a problem while processing your request."

                  }

                </p>

              </div>

            </div>

        )}


        {/* Markdown assistant response */}

        {isAssistant ? (

          <MarkdownRenderer
            content={message.content}
          />

        ) : (

          <p className="whitespace-pre-wrap wrap-break-word text-sm leading-7">

            {message.content}

          </p>

        )}


        {/* Source citation cards */}

        {isAssistant && sources.length > 0 && (

          <Collapsible

            open={sourcesOpen}

            onOpenChange={setSourcesOpen}

            className="space-y-3"

          >

            <CollapsibleTrigger asChild>

              <Button

                variant="ghost"

                size="sm"

                className="w-full justify-start gap-2 px-0"

              >

                <BookOpen className="size-4" />

                Sources ({sources.length})

                <ChevronDown

                  className={cn(

                    "ml-auto size-4 transition-transform",

                    sourcesOpen && "rotate-180"

                  )}

                />

              </Button>

            </CollapsibleTrigger>


            <CollapsibleContent>

              <div className="grid gap-2 lg:grid-cols-2">

                {sources.map((source, index) => (

                  <SourceCard

                    key={`${source.source_id}-${index}`}

                    source={source}

                  />

                ))}

              </div>

            </CollapsibleContent>

          </Collapsible>

        )}


        {/* Message actions and metadata */}

        <div className="flex flex-wrap items-center justify-between gap-2">

          <MessageActions

            content={message.content}

            onInspect={
              isAssistant ? handleInspect : undefined
            }

            isSelected={isSelected}

          />


          {isAssistant && (

            <div className="flex flex-wrap items-center gap-3 text-[11px] text-muted-foreground">

              <span>

                {sources.length}{" "}
                {sources.length === 1
                  ? "source"
                  : "sources"
                }

              </span>

              {message.execution_time_ms > 0 && (

                <span className="flex items-center gap-1">

                  <Clock className="size-3" />

                  {(
                    message.execution_time_ms / 1000
                  ).toFixed(2)}s

                </span>

              )}

            </div>

          )}

        </div>

      </div>

    </article>

  )

})