import { useState } from "react"

import {
  Copy,
  Check,
  Workflow
} from "lucide-react"

import { toast } from "sonner"

import { Button } from "@/components/ui/button"

import {
  Tooltip,
  TooltipContent,
  TooltipTrigger
} from "@/components/ui/tooltip"


interface MessageActionsProps {

  content: string

  onInspect?: () => void

  isSelected?: boolean

}


export function MessageActions({

  content,

  onInspect,

  isSelected = false

}: MessageActionsProps) {

  const [copied, setCopied] = useState(false)


  async function handleCopy() {

    try {

      await navigator.clipboard.writeText(content)

      setCopied(true)

      toast.success("Response copied to clipboard.")

    } catch {

      toast.error("Unable to copy response.")

    }

  }


  return (

    <div className="flex flex-wrap items-center gap-1">

      {/* Copy response */}

      <Tooltip>

        <TooltipTrigger asChild>

          <Button

            variant="ghost"

            size="icon"

            className="size-8 text-muted-foreground"

            aria-label={
              copied ? "Response copied" : "Copy response"
            }

            onClick={handleCopy}

          >

            {copied
              ? <Check aria-hidden="true" className="size-4" />
              : <Copy aria-hidden="true" className="size-4" />
            }

          </Button>

        </TooltipTrigger>

        <TooltipContent>

          {copied ? "Copied" : "Copy response"}

        </TooltipContent>

      </Tooltip>


      {/* Inspect agent execution */}

      {onInspect && (

        <Tooltip>

          <TooltipTrigger asChild>

            <Button

              variant={isSelected ? "secondary" : "ghost"}

              size="icon"

              className="size-8 text-muted-foreground"

              aria-label="Inspect agent execution"

              aria-pressed={isSelected}

              onClick={onInspect}

            >

              <Workflow aria-hidden="true" className="size-4" />

            </Button>

          </TooltipTrigger>

          <TooltipContent>

            Inspect agent execution

          </TooltipContent>

        </Tooltip>

      )}

    </div>

  )

}