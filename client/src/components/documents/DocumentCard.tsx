
import { useState } from "react"

import {
  FileText,
  File,
  Trash2,
  CalendarDays,
  Layers,
  HardDrive,
  Check,
  Loader2
} from "lucide-react"

import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Card } from "@/components/ui/card"

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger
} from "@/components/ui/alert-dialog"

import { useDeleteDocument } from "@/hooks/useDocuments"

import { useAppStore } from "@/store/app.store"

import type { DocumentResponse } from "@/types/document"

import { cn } from "@/lib/utils"


interface DocumentCardProps {

  document: DocumentResponse

  disabled?: boolean

}


// ==========================================
// Format file size
// ==========================================

function formatFileSize(bytes: number): string {

  if (bytes < 1024) {

    return `${bytes} B`

  }

  if (bytes < 1024 * 1024) {

    return `${(bytes / 1024).toFixed(1)} KB`

  }

  return `${(bytes / 1024 / 1024).toFixed(2)} MB`

}


// ==========================================
// Format upload date
// ==========================================

function formatDate(date: string): string {

  return new Date(date).toLocaleDateString(

    "en-IN",

    {
      day: "numeric",
      month: "short",
      year: "numeric"
    }

  )

}


// ==========================================
// Document card
// ==========================================

export function DocumentCard({
  document,
  disabled = false
}: DocumentCardProps) {

  const [confirmOpen, setConfirmOpen] =
    useState(false)

  const deleteDocument = useDeleteDocument()

  // Subscribe only to this document's selection status
  const isSelected = useAppStore(
    (state) => state.selectedDocumentId === document.id
  )

  const setSelectedDocument = useAppStore(
    (state) => state.setSelectedDocument
  )

  const isDeleting =
    deleteDocument.isPending

  const isBusy = disabled || isDeleting


  function handleDelete() {

    if (isBusy) return

    deleteDocument.mutate(

      document.id,

      {
        onSuccess: () => {
          setConfirmOpen(false)
        }
      }

    )

  }


  return (

    <Card

      className={cn(

        "gap-3 p-4 transition-colors",

        isSelected &&
          "border-primary bg-accent/30"

      )}

    >

      {/* Document header */}

      <div className="flex items-start gap-3">

        <div className="flex size-11 shrink-0 items-center justify-center rounded-lg bg-muted">

          {document.file_type === "pdf"

            ? <FileText className="size-5" />

            : <File className="size-5" />

          }

        </div>


        <div className="min-w-0 flex-1 space-y-1">

          <h3

            title={document.file_name}

            className="truncate text-sm font-semibold"

          >

            {document.file_name}

          </h3>

          <div className="flex flex-wrap items-center gap-2">

            <Badge
              variant="outline"
              className="text-[10px] uppercase"
            >

              {document.file_type}

            </Badge>

            <Badge
              variant="secondary"
              className="text-[10px] capitalize"
            >

              {isDeleting
                ? "Deleting"
                : document.status
              }

            </Badge>

          </div>

        </div>


        {/* Delete confirmation */}

        <AlertDialog

          open={confirmOpen}

          onOpenChange={(open) => {

            if (!isDeleting) {
              setConfirmOpen(open)
            }

          }}

        >

          <AlertDialogTrigger asChild>

            <Button

              variant="ghost"

              size="icon"

              aria-label={`Delete ${document.file_name}`}

              disabled={isBusy}

              className="shrink-0 text-muted-foreground hover:text-destructive"

            >

              <Trash2 aria-hidden="true" className="size-4" />

            </Button>

          </AlertDialogTrigger>


          <AlertDialogContent>

            <AlertDialogHeader>

              <AlertDialogTitle>

                Delete document?

              </AlertDialogTitle>

              <AlertDialogDescription>

                This will permanently remove{" "}

                <strong className="wrap-break-word text-foreground">

                  {document.file_name}

                </strong>

                {" "}and its indexed vectors from your
                knowledge base.

                Existing chat history will be preserved.

                This action cannot be undone.

              </AlertDialogDescription>

            </AlertDialogHeader>


            <AlertDialogFooter>

              <AlertDialogCancel disabled={isDeleting}>

                Cancel

              </AlertDialogCancel>

              <AlertDialogAction

                disabled={isBusy}

                className="bg-destructive text-white hover:bg-destructive/90"

                onClick={(event) => {

                  event.preventDefault()
                  handleDelete()

                }}

              >

                {isDeleting && (

                  <Loader2 className="size-4 animate-spin" />

                )}

                {isDeleting
                  ? "Deleting..."
                  : "Delete document"
                }

              </AlertDialogAction>

            </AlertDialogFooter>

          </AlertDialogContent>

        </AlertDialog>

      </div>


      {/* Document metadata */}

      <div className="grid grid-cols-2 gap-3 rounded-lg bg-muted/40 p-3">

        <div className="flex items-center gap-2">

          <HardDrive className="size-4 shrink-0 text-muted-foreground" />

          <div>

            <p className="text-[10px] text-muted-foreground">

              File size

            </p>

            <p className="text-xs font-medium">

              {formatFileSize(document.file_size)}

            </p>

          </div>

        </div>


        <div className="flex items-center gap-2">

          <Layers className="size-4 shrink-0 text-muted-foreground" />

          <div>

            <p className="text-[10px] text-muted-foreground">

              Chunks

            </p>

            <p className="text-xs font-medium">

              {document.total_chunks}

            </p>

          </div>

        </div>


        <div className="col-span-2 flex items-center gap-2">

          <CalendarDays className="size-4 shrink-0 text-muted-foreground" />

          <div>

            <p className="text-[10px] text-muted-foreground">

              Uploaded on

            </p>

            <p className="text-xs font-medium">

              {formatDate(document.created_at)}

            </p>

          </div>

        </div>

      </div>


      {/* Select document */}

      <Button

        size="sm"

        variant={isSelected ? "secondary" : "outline"}

        disabled={
          isBusy ||
          document.status !== "ready"
        }

        className="w-full"

        onClick={() => {

          setSelectedDocument(

            isSelected ? null : document.id

          )

        }}

      >

        {isSelected && (

          <Check className="size-4" />

        )}

        {isSelected
          ? "Selected for chat"
          : "Use this document"
        }

      </Button>

    </Card>

  )

}
