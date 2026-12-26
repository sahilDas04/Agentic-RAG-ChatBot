import { useState } from "react"

import {
  Search,
  Files,
  RefreshCw,
  Database
} from "lucide-react"

import { Input } from "@/components/ui/input"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from "@/components/ui/select"

import { DocumentCard } from "@/components/documents/DocumentCard"

import { useDocuments } from "@/hooks/useDocuments"

import { useAppStore } from "@/store/app.store"

import { getErrorMessage } from "@/services/api"


interface DocumentListProps {
  disabled?: boolean
}


export function DocumentList({
  disabled = false
}: DocumentListProps) {

  const [search, setSearch] = useState("")

  const [fileType, setFileType] = useState("all")

  const documents = useDocuments()

  const selectedDocumentId = useAppStore(
    (state) => state.selectedDocumentId
  )

  const setSelectedDocument = useAppStore(
    (state) => state.setSelectedDocument
  )


  // ==========================================
  // Search and filter
  // ==========================================

  const filteredDocuments =

    documents.data?.filter((document) => {

      const matchesSearch =

        document.file_name
          .toLowerCase()
          .includes(search.trim().toLowerCase())

      const matchesType =

        fileType === "all" ||

        document.file_type === fileType

      return matchesSearch && matchesType

    }) ?? []


  return (

    <div className="space-y-4">

      {/* List heading */}

      <div className="flex items-center justify-between gap-2">

        <div>

          <h3 className="text-sm font-semibold">

            Indexed documents

          </h3>

          <p className="text-xs text-muted-foreground">

            {documents.data?.length ?? 0} documents
            in your knowledge base

          </p>

        </div>

        <Button

          variant="ghost"

          size="icon"

          aria-label="Refresh documents"

          disabled={
            disabled ||
            documents.isFetching
          }

          onClick={() => documents.refetch()}

        >

          <RefreshCw
            aria-hidden="true"
            className={`size-4 ${
              documents.isFetching
                ? "animate-spin"
                : ""
            }`}
          />

        </Button>

      </div>


      {/* Search and filter */}

      <div className="flex flex-col gap-2 sm:flex-row">

        <div className="relative min-w-0 flex-1">

          <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />

          <Input

            value={search}

            onChange={(event) =>
              setSearch(event.target.value)
            }

            placeholder="Search documents..."

            aria-label="Search documents"

            className="pl-9"

          />

        </div>

        <Select

          value={fileType}

          onValueChange={setFileType}

        >

          <SelectTrigger

            aria-label="Filter by file type"

            className="w-full sm:w-32"

          >

            <SelectValue />

          </SelectTrigger>

          <SelectContent>

            <SelectItem value="all">

              All types

            </SelectItem>

            <SelectItem value="pdf">

              PDF

            </SelectItem>

            <SelectItem value="txt">

              TXT

            </SelectItem>

          </SelectContent>

        </Select>

      </div>


      {/* Search all documents */}

      <Button

        variant={
          selectedDocumentId === null
            ? "secondary"
            : "outline"
        }

        className="w-full"

        disabled={disabled}

        onClick={() => setSelectedDocument(null)}

      >

        <Database className="size-4" />

        Search across all documents

      </Button>


      {/* Loading state */}

      {documents.isLoading && (

        <div className="grid gap-3 sm:grid-cols-2">

          {[1, 2].map((item) => (

            <Skeleton

              key={item}

              className="h-52 rounded-xl"

            />

          ))}

        </div>

      )}


      {/* Error state */}

      {documents.isError && (

        <div className="space-y-3 rounded-lg border p-6 text-center">

          <p className="text-sm text-destructive">

            {getErrorMessage(documents.error)}

          </p>

          <Button

            variant="outline"

            size="sm"

            disabled={disabled}

            onClick={() => documents.refetch()}

          >

            Try again

          </Button>

        </div>

      )}


      {/* Empty state */}

      {documents.isSuccess &&
        filteredDocuments.length === 0 && (

          <div className="flex flex-col items-center gap-3 rounded-xl border border-dashed px-4 py-10 text-center">

            <Files className="size-10 text-muted-foreground/50" />

            <h3 className="text-sm font-medium">

              {documents.data.length === 0

                ? "No documents yet"

                : "No matching documents"

              }

            </h3>

            <p className="text-xs text-muted-foreground">

              {documents.data.length === 0

                ? "Upload a PDF or TXT file to get started."

                : "Try changing your search or filter."

              }

            </p>

          </div>

      )}


      {/* Document cards */}

      {documents.isSuccess && (

        <div className="grid gap-3 sm:grid-cols-2">

          {filteredDocuments.map((document) => (

            <DocumentCard

              key={document.id}

              document={document}

              disabled={disabled}

            />

          ))}

        </div>

      )}

    </div>

  )

}