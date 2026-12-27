import {
  ShieldCheck,
  ShieldAlert,
  ShieldQuestion,
  AlertCircle
} from "lucide-react"

import { Card } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"

import type { MessageResponse } from "@/types/chat"


interface GroundingStatusProps {
  message: MessageResponse
}


export function GroundingStatus({
  message
}: GroundingStatusProps) {

  const isGrounded =

    message.status === "success" &&
    message.grounded === true


  const isError = message.status === "error"

  const isFallback = message.status === "fallback"


  const verificationNode =

    [...(message.execution_trace ?? [])]
      .reverse()
      .find((node) => node.node === "verify_answer")


  const verificationReason =

    verificationNode?.details?.hallucination_reason ??

    verificationNode?.details?.reason


  const Icon = isGrounded

    ? ShieldCheck

    : isError

      ? AlertCircle

      : isFallback

        ? ShieldAlert

        : ShieldQuestion


  const label = isGrounded

    ? "Grounded"

    : isError

      ? "Execution error"

      : isFallback

        ? "Fallback"

        : "Not verified"


  const description = isGrounded

    ? "The agent reported that the answer is supported by the retrieved document context."

    : isError

      ? "The agent encountered an error during execution."

      : isFallback

        ? "The agent could not produce a verified answer within the configured retry limits."

        : "Grounding verification was not confirmed."


  return (

    <Card className="gap-3 p-3">

      <div className="flex items-center gap-2">

        <Icon className="size-5 shrink-0 text-muted-foreground" />

        <h3 className="flex-1 text-xs font-semibold">

          Grounding verification

        </h3>

        <Badge

          variant={isError ? "destructive" : "secondary"}

          className="text-[10px]"

        >

          {label}

        </Badge>

      </div>

      <p className="text-xs leading-relaxed text-muted-foreground">

        {description}

      </p>


      {typeof verificationReason === "string" &&

        verificationReason.trim() && (

          <div className="space-y-1 rounded-lg bg-muted/50 p-3">

            <p className="text-[11px] font-medium">

              Verification reason

            </p>

            <p className="wrap-break-word text-xs leading-relaxed text-muted-foreground">

              {verificationReason}

            </p>

          </div>

      )}


      {message.error && (

        <p className="wrap-break-word text-xs text-destructive">

          {message.error}

        </p>

      )}

    </Card>

  )

}