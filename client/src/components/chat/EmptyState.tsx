import {
  Bot,
  FileText,
  BookOpen,
  ListChecks,
  Lightbulb
} from "lucide-react"

import { Card } from "@/components/ui/card"


const suggestions = [

  {
    icon: FileText,
    title: "Summarize document",
    description: "Extract important information",
    prompt: "Summarize the key points of this document."
  },

  {
    icon: BookOpen,
    title: "Explain a concept",
    description: "Understand complex topics",
    prompt: "Explain the main concepts in this document."
  },

  {
    icon: ListChecks,
    title: "Extract key points",
    description: "Identify important findings",
    prompt: "List the most important findings in this document."
  },

  {
    icon: Lightbulb,
    title: "Generate questions",
    description: "Explore your knowledge",
    prompt: "Generate five questions based on this document."
  }

]


interface EmptyStateProps {
  onSuggestion: (prompt: string) => void
}


export function EmptyState({
  onSuggestion
}: EmptyStateProps) {

  return (

    <div className="flex min-h-full flex-col items-center justify-center px-4 py-10">

      <div className="w-full max-w-xl space-y-8">

        {/* Welcome message */}

        <div className="space-y-4 text-center">

          <div className="mx-auto flex size-16 items-center justify-center rounded-2xl bg-primary/10">

            <Bot className="size-8 text-primary" />

          </div>

          <h2 className="text-2xl font-semibold tracking-tight sm:text-3xl">

            How can I help you?

          </h2>

          <p className="mx-auto max-w-md text-sm leading-relaxed text-muted-foreground">

            Ask questions, explore insights and get
            document-grounded answers powered by Agentic RAG.

          </p>

        </div>


        {/* Suggested questions */}

        <div className="grid gap-3 sm:grid-cols-2">

          {suggestions.map((suggestion) => (

            <Card

              key={suggestion.title}

              className="gap-0 p-0 transition-colors hover:bg-accent/50"

            >

              <button

                type="button"

                className="flex h-full w-full items-start gap-3 rounded-xl p-4 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"

                onClick={() =>
                  onSuggestion(suggestion.prompt)
                }

              >

                <suggestion.icon className="mt-0.5 size-5 shrink-0 text-muted-foreground" />

                <div className="space-y-1">

                  <p className="text-sm font-medium">
                    {suggestion.title}
                  </p>

                  <p className="text-xs text-muted-foreground">
                    {suggestion.description}
                  </p>

                </div>

              </button>

            </Card>

          ))}

        </div>

      </div>

    </div>

  )
}