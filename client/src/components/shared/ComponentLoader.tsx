import { Loader2 } from "lucide-react"

import { cn } from "@/lib/utils"


interface ComponentLoaderProps {

  message?: string

  className?: string

}


export function ComponentLoader({

  message = "Loading component...",

  className

}: ComponentLoaderProps) {

  return (

    <div

      role="status"

      aria-live="polite"

      className={cn(

        "flex min-h-40 flex-col items-center justify-center gap-3 p-4",

        className

      )}

    >

      <Loader2

        aria-hidden="true"

        className="size-6 animate-spin text-muted-foreground motion-reduce:animate-none"

      />

      <p className="text-xs text-muted-foreground">

        {message}

      </p>

    </div>

  )

}