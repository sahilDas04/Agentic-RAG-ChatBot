import {
  Timer,
  Workflow,
  RefreshCw,
  Repeat,
  BookOpen,
  type LucideIcon
} from "lucide-react"

import { Card } from "@/components/ui/card"

import type { MessageResponse } from "@/types/chat"


interface AgentMetricsProps {
  message: MessageResponse
}


interface MetricCardProps {
  label: string
  value: string | number
  icon: LucideIcon
}


function MetricCard({
  label,
  value,
  icon: Icon
}: MetricCardProps) {

  return (

    <Card className="min-w-0 gap-2 p-3">

      <div className="flex items-center gap-2">

        <Icon className="size-3.5 shrink-0 text-muted-foreground" />

        <span className="text-[11px] text-muted-foreground">

          {label}

        </span>

      </div>

      <p className="text-xl font-semibold tracking-tight tabular-nums">

        {value}

      </p>

    </Card>

  )

}


export function AgentMetrics({
  message
}: AgentMetricsProps) {

  const executionTime =

    message.execution_time_ms >= 1000

      ? `${(message.execution_time_ms / 1000).toFixed(2)}s`

      : `${message.execution_time_ms}ms`


  return (

    <div className="space-y-3">

      <h3 className="text-xs font-semibold">

        Execution metrics

      </h3>

      <div className="grid grid-cols-2 gap-2">

        <MetricCard

          label="Execution time"

          value={executionTime}

          icon={Timer}

        />

        <MetricCard

          label="Executed nodes"

          value={message.execution_trace?.length ?? 0}

          icon={Workflow}

        />

        <MetricCard

          label="Retrieval retries"

          value={message.retrieval_retries}

          icon={RefreshCw}

        />

        <MetricCard

          label="Generation retries"

          value={message.generation_retries}

          icon={Repeat}

        />

        <MetricCard

          label="Cited sources"

          value={message.sources?.length ?? 0}

          icon={BookOpen}

        />

      </div>

    </div>

  )

}