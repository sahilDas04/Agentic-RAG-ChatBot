import {
  Database,
  SearchCheck,
  RefreshCw,
  Sparkles,
  ShieldCheck,
  Repeat,
  CheckCircle2,
  ShieldAlert,
  Workflow,
  ChevronDown,
  Clock,
  Copy,
  AlertCircle,
  type LucideIcon
} from "lucide-react"

import { toast } from "sonner"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger
} from "@/components/ui/accordion"

import type { TraceResponse } from "@/types/chat"

import { cn } from "@/lib/utils"


interface ExecutionTraceProps {
  trace: TraceResponse[]
}


// ==========================================
// LangGraph node configuration
// ==========================================

const NODE_CONFIG: Record<
  string,
  {
    label: string
    icon: LucideIcon
  }
> = {

  retrieve_documents: {
    label: "Retrieve documents",
    icon: Database
  },

  grade_relevance: {
    label: "Grade relevance",
    icon: SearchCheck
  },

  rewrite_query: {
    label: "Rewrite query",
    icon: RefreshCw
  },

  generate_answer: {
    label: "Generate answer",
    icon: Sparkles
  },

  verify_answer: {
    label: "Verify answer",
    icon: ShieldCheck
  },

  retry_generation: {
    label: "Retry generation",
    icon: Repeat
  },

  finalize_answer: {
    label: "Finalize answer",
    icon: CheckCircle2
  },

  fallback_response: {
    label: "Fallback response",
    icon: ShieldAlert
  }

}


// ==========================================
// Format execution duration
// ==========================================

function formatDuration(duration: number) {

  return duration >= 1000

    ? `${(duration / 1000).toFixed(2)}s`

    : `${Math.round(duration)}ms`

}


// ==========================================
// Format timestamp
// ==========================================

function formatTimestamp(timestamp: string) {

  const date = new Date(timestamp)

  if (Number.isNaN(date.getTime())) {

    return timestamp

  }

  return date.toLocaleTimeString("en-IN", {

    hour: "2-digit",

    minute: "2-digit",

    second: "2-digit",

    hour12: false

  })

}


// ==========================================
// Execution timeline
// ==========================================

export function ExecutionTrace({
  trace
}: ExecutionTraceProps) {

  const totalDuration = trace.reduce(

    (total, node) => total + Math.max(0, node.duration_ms),

    0

  )


  async function copyTrace() {

    try {

      await navigator.clipboard.writeText(

        JSON.stringify(trace, null, 2)

      )

      toast.success("Execution trace copied.")

    } catch {

      toast.error("Unable to copy execution trace.")

    }

  }


  if (!trace.length) {

    return (

      <div className="rounded-xl border border-dashed p-5 text-center">

        <Workflow className="mx-auto mb-3 size-7 text-muted-foreground" />

        <p className="text-xs text-muted-foreground">

          No execution trace available.

        </p>

      </div>

    )

  }


  return (

    <div className="space-y-3">

      {/* Timeline heading */}

      <div className="flex items-center justify-between gap-2">

        <div>

          <h3 className="text-xs font-semibold">

            Execution timeline

          </h3>

          <p className="text-[11px] text-muted-foreground">

            {trace.length} recorded steps

          </p>

        </div>

        <Button

          variant="ghost"

          size="icon"

          className="size-7"

          aria-label="Copy execution trace"

          onClick={copyTrace}

        >

          <Copy aria-hidden="true" className="size-3.5" />

        </Button>

      </div>


      <Accordion

        type="multiple"

        className="space-y-0"

      >

        {trace.map((node, index) => {

          const config = NODE_CONFIG[node.node]

          const Icon = config?.icon ?? Workflow

          const label = config?.label ??

            node.node.replaceAll("_", " ")


          const isError =

            ["error", "failed"].includes(

              node.status.toLowerCase()

            )


          const durationPercentage = totalDuration > 0

            ? Math.min(

                100,

                Math.max(

                  0,

                  node.duration_ms / totalDuration * 100

                )

              )

            : 0


          return (

            <AccordionItem

              key={`${node.node}-${index}`}

              value={`${node.node}-${index}`}

              className="relative border-b-0 pl-9"

            >

              {/* Timeline connector */}

              {index < trace.length - 1 && (

                <div className="absolute bottom-0 left-[13px] top-8 w-px bg-border" />

              )}


              {/* Node icon */}

              <div

                className={cn(

                  "absolute left-0 top-3 flex size-7 items-center justify-center rounded-lg border bg-background",

                  isError && "text-destructive"

                )}

              >

                {isError

                  ? <AlertCircle className="size-3.5" />

                  : <Icon className="size-3.5" />

                }

              </div>


              {/* Expandable node heading */}

              <AccordionTrigger className="py-3 text-left hover:no-underline [&>svg]:hidden">

                <div className="min-w-0 flex-1 space-y-2">

                  <div className="flex items-center gap-2">

                    <span className="min-w-0 flex-1 text-xs font-medium capitalize">

                      {label}

                    </span>

                    <ChevronDown className="size-3.5 shrink-0 text-muted-foreground" />

                  </div>


                  <div className="flex flex-wrap items-center gap-2">

                    <Badge

                      variant={isError ? "destructive" : "secondary"}

                      className="text-[9px] capitalize"

                    >

                      {node.status}

                    </Badge>

                    <span className="flex items-center gap-1 text-[10px] text-muted-foreground">

                      <Clock className="size-3" />

                      {formatDuration(node.duration_ms)}

                    </span>

                  </div>


                  {/* Relative execution duration */}

                  <div className="h-1 overflow-hidden rounded-full bg-muted">

                    <div

                      className="h-full rounded-full bg-muted-foreground/60"

                      style={{

                        width: `${durationPercentage}%`

                      }}

                    />

                  </div>

                </div>

              </AccordionTrigger>


              {/* Expanded execution details */}

              <AccordionContent className="pb-4">

                <div className="space-y-3 rounded-lg border bg-muted/20 p-3">

                  <div className="space-y-1">

                    <p className="text-[10px] font-medium text-muted-foreground">

                      Execution message

                    </p>

                    <p className="wrap-break-word text-xs leading-relaxed">

                      {node.message}

                    </p>

                  </div>


                  <div className="space-y-1">

                    <p className="text-[10px] font-medium text-muted-foreground">

                      Timestamp

                    </p>

                    <p className="font-mono text-[11px]">

                      {formatTimestamp(node.timestamp)}

                    </p>

                  </div>


                  <div className="space-y-1">

                    <p className="text-[10px] font-medium text-muted-foreground">

                      Node identifier

                    </p>

                    <p className="wrap-break-word font-mono text-[11px]">

                      {node.node}

                    </p>

                  </div>


                  {node.details &&

                    Object.keys(node.details).length > 0 && (

                      <div className="space-y-2">

                        <p className="text-[10px] font-medium text-muted-foreground">

                          Execution metadata

                        </p>

                        <pre className="max-h-64 overflow-auto whitespace-pre-wrap wrap-break-word rounded-md border bg-background p-2 font-mono text-[10px] leading-relaxed">

                          {JSON.stringify(node.details, null, 2)}

                        </pre>

                      </div>

                  )}

                </div>

              </AccordionContent>

            </AccordionItem>

          )

        })}

      </Accordion>

    </div>

  )

}