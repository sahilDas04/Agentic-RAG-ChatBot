import { Loader2 } from "lucide-react"

import { cn } from "@/lib/utils"


interface LoadingSpinnerProps {
  message?: string
  className?: string
}


export function LoadingSpinner({
  message = "Loading...",
  className
}: LoadingSpinnerProps) {

  return (

    <div
      role="status"
      className={cn(
        "flex flex-col items-center justify-center gap-3 p-6",
        className
      )}
    >

      <Loader2
        className="size-6 animate-spin text-muted-foreground"
      />

      <p className="text-sm text-muted-foreground">
        {message}
      </p>

    </div>

  )
}