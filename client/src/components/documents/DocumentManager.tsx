import { lazy, Suspense } from "react"

import { useIsMutating } from "@tanstack/react-query"

import { Files, Loader2 } from "lucide-react"

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle
} from "@/components/ui/dialog"

import { Separator } from "@/components/ui/separator"


// Lazy-load document upload component

const DocumentUpload = lazy(() =>
  import("@/components/documents/DocumentUpload")
    .then((module) => ({
      default: module.DocumentUpload
    }))
)


// Lazy-load document list component

const DocumentList = lazy(() =>
  import("@/components/documents/DocumentList")
    .then((module) => ({
      default: module.DocumentList
    }))
)


// Document content loading fallback

function DocumentContentLoader({
  message
}: {
  message: string
}) {

  return (

    <div
      role="status"
      className="flex min-h-32 flex-col items-center justify-center gap-3 rounded-lg border bg-muted/30 p-6"
    >

      <Loader2 className="size-6 animate-spin text-muted-foreground" />

      <p className="text-sm text-muted-foreground">

        {message}

      </p>

    </div>

  )

}


interface DocumentManagerProps {

  open: boolean

  onOpenChange: (open: boolean) => void

}


export function DocumentManager({
  open,
  onOpenChange
}: DocumentManagerProps) {

  const pendingMutations = useIsMutating()

  const isBusy = pendingMutations > 0


  function handleOpenChange(nextOpen: boolean) {

    // Prevent closing during an active operation

    if (!nextOpen && isBusy) return

    onOpenChange(nextOpen)

  }


  return (

    <Dialog

      open={open}

      onOpenChange={handleOpenChange}

    >

      <DialogContent

        className="flex max-h-[90svh] w-[calc(100%-2rem)] max-w-[calc(100%-2rem)] flex-col gap-0 overflow-hidden p-0 sm:max-w-3xl"

        onEscapeKeyDown={(event) => {

          if (isBusy) event.preventDefault()

        }}

        onInteractOutside={(event) => {

          if (isBusy) event.preventDefault()

        }}

      >

        {/* Dialog header */}

        <DialogHeader className="shrink-0 border-b p-5 pr-12 sm:p-6 sm:pr-12">

          <div className="flex items-center gap-3">

            <div className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-muted">

              <Files className="size-5" />

            </div>

            <div className="min-w-0 text-left">

              <DialogTitle>

                Document management

              </DialogTitle>

              <DialogDescription className="mt-1">

                Upload and manage your knowledge base.

              </DialogDescription>

            </div>

          </div>

        </DialogHeader>


        {/* Scrollable dialog content */}

        <div className="min-h-0 flex-1 space-y-6 overflow-y-auto p-4 sm:p-6">

          {/* Lazy-loaded document upload */}

          <Suspense

            fallback={

              <DocumentContentLoader
                message="Loading document uploader..."
              />

            }

          >

            <DocumentUpload disabled={isBusy} />

          </Suspense>


          <Separator />


          {/* Lazy-loaded document list */}

          <Suspense

            fallback={

              <DocumentContentLoader
                message="Loading documents..."
              />

            }

          >

            <DocumentList disabled={isBusy} />

          </Suspense>

        </div>


        {/* Dialog footer */}

        <div className="flex shrink-0 items-center gap-2 border-t px-5 py-3">

          {isBusy && (

            <Loader2 className="size-4 animate-spin text-muted-foreground" />

          )}

          <p className="text-xs text-muted-foreground">

            {isBusy

              ? "An operation is in progress. Please wait."

              : "Supported formats: PDF and TXT. Maximum size: 25 MB."

            }

          </p>

        </div>

      </DialogContent>

    </Dialog>

  )

}