import { Bot, Loader2 } from "lucide-react"


export function TypingIndicator() {

  return (

    <div

      role="status"

      aria-live="polite"

      className="flex items-start gap-3"

    >

      <div className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground">

        <Bot className="size-4" />

      </div>

      <div className="min-w-0 flex-1 space-y-3">

        <p className="text-xs font-semibold">

          Agentic RAG

        </p>

        <div className="flex items-center gap-2">

          <Loader2 className="size-4 animate-spin text-muted-foreground" />

          <span className="text-sm text-muted-foreground">

            Agent is processing your question...

          </span>

        </div>

        <div className="flex items-center gap-1.5">

          {[0, 1, 2].map((index) => (

            <span

              key={index}

              className="size-2 animate-bounce rounded-full bg-muted-foreground/50 motion-reduce:animate-none"

              style={{
                animationDelay: `${index * 150}ms`
              }}

            />

          ))}

        </div>

        <p className="text-xs text-muted-foreground">

          Retrieving information and preparing a
          document-grounded response.

        </p>

      </div>

    </div>

  )

}