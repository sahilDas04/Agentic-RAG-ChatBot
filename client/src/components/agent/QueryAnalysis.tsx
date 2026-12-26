import {
  Search,
  ArrowDown,
  RefreshCw,
  Copy
} from "lucide-react"

import { toast } from "sonner"

import { Card } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"


interface QueryAnalysisProps {

  originalQuestion: string | null

  finalQuery: string | null

  retrievalRetries: number

}


export function QueryAnalysis({

  originalQuestion,

  finalQuery,

  retrievalRetries

}: QueryAnalysisProps) {

  const wasRewritten =

    Boolean(originalQuestion && finalQuery) &&

    originalQuestion?.trim() !== finalQuery?.trim()


  async function copyQuery() {

    if (!finalQuery) return

    try {

      await navigator.clipboard.writeText(finalQuery)

      toast.success("Retrieval query copied.")

    } catch {

      toast.error("Unable to copy query.")

    }

  }


  return (

    <Card className="gap-3 p-3">

      <div className="flex items-center gap-2">

        <Search className="size-4 text-muted-foreground" />

        <h3 className="flex-1 text-xs font-semibold">

          Query analysis

        </h3>

        {wasRewritten && (

          <Badge

            variant="secondary"

            className="gap-1 text-[10px]"

          >

            <RefreshCw className="size-3" />

            Rewritten

          </Badge>

        )}

      </div>


      <div className="space-y-2">

        <p className="text-[11px] font-medium text-muted-foreground">

          Original question

        </p>

        <div className="rounded-lg border bg-background p-3">

          <p className="whitespace-pre-wrap wrap-break-word text-xs leading-relaxed">

            {originalQuestion ?? "Original question unavailable."}

          </p>

        </div>

      </div>


      <div className="flex justify-center">

        <ArrowDown className="size-4 text-muted-foreground" />

      </div>


      <div className="space-y-2">

        <div className="flex items-center justify-between">

          <p className="text-[11px] font-medium text-muted-foreground">

            Final retrieval query

          </p>

          <Button

            variant="ghost"

            size="icon"

            className="size-6"

            disabled={!finalQuery}

            aria-label="Copy retrieval query"

            onClick={copyQuery}

          >

            <Copy aria-hidden="true" className="size-3" />

          </Button>

        </div>

        <div className="rounded-lg bg-muted/50 p-3">

          <p className="whitespace-pre-wrap wrap-break-word text-xs leading-relaxed">

            {finalQuery ?? "Final query unavailable."}

          </p>

        </div>

      </div>


      <p className="text-[11px] text-muted-foreground">

        Retrieval retries: {retrievalRetries}

      </p>

    </Card>

  )

}