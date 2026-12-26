import { useCallback, useState } from "react"

import {
  CloudUpload,
  FileText,
  X,
  Loader2,
  Upload
} from "lucide-react"

import {
  useDropzone,
  type FileRejection
} from "react-dropzone"

import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Progress } from "@/components/ui/progress"

import { useUploadDocument } from "@/hooks/useDocuments"

import { cn } from "@/lib/utils"


const MAX_FILE_SIZE = 25 * 1024 * 1024


interface DocumentUploadProps {
  disabled?: boolean
}


export function DocumentUpload({
  disabled = false
}: DocumentUploadProps) {

  const [file, setFile] = useState<File | null>(null)

  const [progress, setProgress] = useState(0)

  const upload = useUploadDocument()

  const isBusy = disabled || upload.isPending


  // ==========================================
  // File selection and validation
  // ==========================================

  const onDrop = useCallback(
    (
      acceptedFiles: File[],
      rejectedFiles: FileRejection[]
    ) => {

      if (rejectedFiles.length > 0) {

        rejectedFiles.forEach((rejection) => {

          rejection.errors.forEach((error) => {

            switch (error.code) {

              case "file-too-large":

                toast.error(
                  "File size must not exceed 25 MB."
                )

                break

              case "file-invalid-type":

                toast.error(
                  "Only PDF and TXT files are supported."
                )

                break

              case "too-many-files":

                toast.error(
                  "Please select one document at a time."
                )

                break

              default:

                toast.error(error.message)

            }

          })

        })

        return

      }

      const selectedFile = acceptedFiles[0]

      if (selectedFile) {

        if (selectedFile.size === 0) {

          toast.error("The selected file is empty.")

          return

        }

        setFile(selectedFile)
        setProgress(0)

      }

    },
    []
  )


  // ==========================================
  // Dropzone configuration
  // ==========================================

  const {
    getRootProps,
    getInputProps,
    isDragActive,
    isDragReject,
    open
  } = useDropzone({

    onDrop,

    accept: {
      "application/pdf": [".pdf"],
      "text/plain": [".txt"]
    },

    maxSize: MAX_FILE_SIZE,

    multiple: false,

    maxFiles: 1,

    disabled: isBusy,

    noClick: true,

    noKeyboard: true

  })


  // ==========================================
  // Upload document
  // ==========================================

  function handleUpload() {

    if (!file || isBusy) return

    setProgress(0)

    upload.mutate(

      {
        file,

        onProgress: (value) => {

          setProgress(
            Math.min(100, Math.max(0, value))
          )

        }
      },

      {
        onSuccess: () => {

          setFile(null)
          setProgress(0)

        }
      }

    )

  }


  function removeFile() {

    if (isBusy) return

    setFile(null)
    setProgress(0)

  }


  return (

    <div className="space-y-4">

      {/* Drag-and-drop area */}

      {!file && (

        <div

          {...getRootProps()}

          className={cn(

            "flex flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed p-8 text-center transition-colors",

            "border-border bg-muted/20",

            isDragActive &&
              "border-primary bg-accent",

            isDragReject &&
              "border-destructive",

            isBusy &&
              "pointer-events-none opacity-50"

          )}

        >

          <input {...getInputProps()} />

          <div className="flex size-14 items-center justify-center rounded-xl bg-muted">

            <CloudUpload className="size-7 text-muted-foreground" />

          </div>

          <div className="space-y-1">

            <h3 className="text-sm font-medium">

              {isDragActive
                ? "Drop your document here"
                : "Drag and drop your document"
              }

            </h3>

            <p className="text-xs text-muted-foreground">

              PDF or TXT files up to 25 MB

            </p>

          </div>

          <Button

            type="button"

            variant="outline"

            size="sm"

            disabled={isBusy}

            onClick={open}

          >

            Browse files

          </Button>

        </div>

      )}


      {/* Selected file */}

      {file && (

        <div className="space-y-4 rounded-xl border bg-card p-4">

          <div className="flex items-center gap-3">

            <div className="flex size-11 shrink-0 items-center justify-center rounded-lg bg-muted">

              <FileText className="size-5 text-muted-foreground" />

            </div>

            <div className="min-w-0 flex-1">

              <p className="truncate text-sm font-medium">

                {file.name}

              </p>

              <p className="text-xs text-muted-foreground">

                {(file.size / 1024 / 1024).toFixed(2)} MB

              </p>

            </div>

            <Button

              variant="ghost"

              size="icon"

              aria-label="Remove selected file"

              disabled={isBusy}

              onClick={removeFile}

            >

              <X aria-hidden="true" className="size-4" />

            </Button>

          </div>


          {/* Upload progress */}

          {upload.isPending && (

            <div
              role="status"
              className="space-y-3"
            >

              <div className="flex items-center justify-between text-xs">

                <span className="text-muted-foreground">

                  {progress === 100
                    ? "Indexing document..."
                    : "Uploading document..."
                  }

                </span>

                <span className="font-medium">

                  {progress}%

                </span>

              </div>

              <Progress

                value={progress}

                aria-label="File upload progress"

                className="h-2"

              />

              {progress === 100 && (

                <div className="flex items-center gap-2 text-xs text-muted-foreground">

                  <Loader2 className="size-4 animate-spin" />

                  Extracting text and generating embeddings...

                </div>

              )}

            </div>

          )}


          {/* Upload button */}

          <Button

            className="w-full"

            disabled={isBusy}

            onClick={handleUpload}

          >

            {upload.isPending

              ? <Loader2 className="size-4 animate-spin" />

              : <Upload className="size-4" />

            }

            {upload.isPending

              ? progress === 100

                ? "Indexing document..."

                : "Uploading..."

              : "Upload document"

            }

          </Button>

        </div>

      )}

    </div>

  )

}