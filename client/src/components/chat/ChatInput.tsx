import {
  useEffect,
  useRef
} from "react"

import {
  ArrowUp,
  Database,
  Loader2
} from "lucide-react"

import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from "@/components/ui/select"

import {
  Tooltip,
  TooltipContent,
  TooltipTrigger
} from "@/components/ui/tooltip"

import { useDocuments } from "@/hooks/useDocuments"

import { useAppStore } from "@/store/app.store"


const MAX_QUESTION_LENGTH = 5000


interface ChatInputProps {

  value: string

  onChange: (value: string) => void

  onSend: () => void

  isPending?: boolean

  disabled?: boolean

}


export function ChatInput({

  value,

  onChange,

  onSend,

  isPending = false,

  disabled = false

}: ChatInputProps) {

  const textareaRef =
    useRef<HTMLTextAreaElement>(null)

  const documents = useDocuments()

  const selectedDocumentId = useAppStore(
    (state) => state.selectedDocumentId
  )

  const setSelectedDocument = useAppStore(
    (state) => state.setSelectedDocument
  )


  const isBusy = disabled || isPending

  const canSend =

    Boolean(value.trim()) &&

    value.length <= MAX_QUESTION_LENGTH &&

    !isBusy


  // Automatically resize textarea

  useEffect(() => {

    const textarea = textareaRef.current

    if (!textarea) return

    textarea.style.height = "auto"

    textarea.style.height =
      `${Math.min(textarea.scrollHeight, 180)}px`

  }, [value])


  return (

    <div className="shrink-0 bg-background px-3 pb-3 pt-2 sm:px-6">

      <div className="mx-auto w-full max-w-3xl">

        <form

          onSubmit={(event) => {

            event.preventDefault()

            if (canSend) {
              onSend()
            }

          }}

          className="rounded-2xl border bg-card p-3 shadow-sm transition-shadow focus-within:ring-1 focus-within:ring-ring"

        >

          {/* Question input */}

          <Textarea

            ref={textareaRef}

            value={value}

            disabled={isBusy}

            maxLength={MAX_QUESTION_LENGTH}

            rows={2}

            aria-label="Ask a question"

            placeholder="Ask anything about your documents..."

            onChange={(event) =>

              onChange(event.target.value)

            }

            onKeyDown={(event) => {

              if (

                event.key === "Enter" &&

                !event.shiftKey &&

                !event.nativeEvent.isComposing

              ) {

                event.preventDefault()

                if (canSend) {
                  onSend()
                }

              }

            }}

            className="min-h-16 max-h-[180px] resize-none overflow-y-auto border-0 bg-transparent px-2 py-2 text-sm shadow-none focus-visible:ring-0 dark:bg-transparent"

          />


          {/* Composer toolbar */}

          <div className="mt-2 flex items-center justify-between gap-2">

            <div className="flex min-w-0 flex-1 items-center gap-2">

              <Database className="hidden size-4 shrink-0 text-muted-foreground sm:block" />

              <Select

                value={selectedDocumentId ?? "all"}

                disabled={isBusy}

                onValueChange={(documentId) =>

                  setSelectedDocument(

                    documentId === "all"
                      ? null
                      : documentId

                  )

                }

              >

                <SelectTrigger

                  aria-label="Select document"

                  className="h-8 w-40 min-w-0 max-w-full text-xs sm:w-56"

                >

                  <SelectValue />

                </SelectTrigger>


                <SelectContent>

                  <SelectItem value="all">

                    All documents

                  </SelectItem>

                  {documents.data?.map((document) => (

                    <SelectItem

                      key={document.id}

                      value={document.id}

                      disabled={document.status !== "ready"}

                    >

                      {document.file_name}

                    </SelectItem>

                  ))}

                </SelectContent>

              </Select>

            </div>


            {/* Character count */}

            <span className="hidden shrink-0 text-[10px] text-muted-foreground sm:inline">

              {value.length}/{MAX_QUESTION_LENGTH}

            </span>


            {/* Send button */}

            <Tooltip>

              <TooltipTrigger asChild>

                <span>

                  <Button

                    type="submit"

                    size="icon"

                    disabled={!canSend}

                    aria-label="Send question"

                    className="size-9 shrink-0 rounded-xl"

                  >

                    {isPending
                      ? <Loader2 aria-hidden="true" className="size-4 animate-spin" />
                      : <ArrowUp aria-hidden="true" className="size-5" />
                    }

                  </Button>

                </span>

              </TooltipTrigger>

              <TooltipContent>

                Send question (Enter)

              </TooltipContent>

            </Tooltip>

          </div>

        </form>


        {/* Keyboard shortcuts */}

        <div className="mt-2 flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-[10px] text-muted-foreground">

          <span className="hidden sm:inline">

            Enter to send

          </span>

          <span className="hidden sm:inline">

            Shift + Enter for new line

          </span>

          <span>

            Verify important information against your sources.

          </span>

        </div>

      </div>

    </div>

  )

}