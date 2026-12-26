import {
  FileText,
  BookOpen,
  Layers
} from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Card } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"

import type { SourceResponse } from "@/types/chat"


interface SourceCardProps {

  source: SourceResponse

}


export function SourceCard({
  source
}: SourceCardProps) {

  const similarity = Math.round(
    source.similarity * 100
  )

  const progress = Math.min(
    100,
    Math.max(0, similarity)
  )


  return (

    <Card className="min-w-0 gap-3 p-3">

      {/* Source header */}

      <div className="flex items-start gap-3">

        <div className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-muted">

          <FileText className="size-4 text-muted-foreground" />

        </div>

        <div className="min-w-0 flex-1 space-y-1">

          <p

            title={source.file_name}

            className="truncate text-xs font-semibold"

          >

            {source.file_name}

          </p>

          <Badge

            variant="outline"

            className="text-[10px]"

          >

            Source {source.source_id}

          </Badge>

        </div>

      </div>


      {/* Page and chunk metadata */}

      <div className="flex flex-wrap items-center gap-3 text-[11px] text-muted-foreground">

        {source.page !== null && (

          <span className="flex items-center gap-1">

            <BookOpen className="size-3" />

            Page {source.page}

          </span>

        )}

        {source.chunk_id && (

          <span

            title={source.chunk_id}

            className="flex min-w-0 items-center gap-1"

          >

            <Layers className="size-3 shrink-0" />

            <span className="max-w-32 truncate">

              {source.chunk_id}

            </span>

          </span>

        )}

      </div>


      {/* Retrieval similarity */}

      <div className="space-y-2">

        <div className="flex items-center justify-between gap-2">

          <span className="text-[11px] text-muted-foreground">

            Retrieval similarity

          </span>

          <span className="text-xs font-semibold">

            {similarity}%

          </span>

        </div>

        <Progress

          value={progress}

          aria-label="Retrieval similarity"

          className="h-1.5"

        />

      </div>

    </Card>

  )

}