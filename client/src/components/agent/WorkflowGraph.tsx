import {
  useEffect,
  useId,
  useState
} from "react"

import mermaid from "mermaid"

import { useTheme } from "next-themes"

import {
  ZoomIn,
  ZoomOut,
  RotateCcw,
  Download,
  Copy,
  RefreshCw,
  Loader2,
  AlertCircle
} from "lucide-react"

import { toast } from "sonner"

import { Button } from "@/components/ui/button"

import {
  Tooltip,
  TooltipContent,
  TooltipTrigger
} from "@/components/ui/tooltip"

import { useWorkflow } from "@/hooks/useChat"

import { getErrorMessage } from "@/services/api"


interface RenderedGraph {

  source: string

  theme: string

  svg: string

  error: string | null

}


// ==========================================
// Read existing website theme colors
// ==========================================

function getThemeColor(

  variable: string,

  fallback: string

): string {

  const value = getComputedStyle(

    document.documentElement

  ).getPropertyValue(variable).trim()

  if (!value) return fallback

  // Convert CSS colors such as OKLCH to RGB
  // for better Mermaid compatibility.

  const element = document.createElement("span")

  element.style.color = value

  if (!element.style.color) return fallback

  document.body.appendChild(element)

  try {

    const color = getComputedStyle(element).color

    const canvas = document.createElement("canvas")

    canvas.width = 1

    canvas.height = 1

    const context = canvas.getContext("2d")

    if (!context) return fallback

    context.fillStyle = color

    context.fillRect(0, 0, 1, 1)

    const [r, g, b] = context.getImageData(

      0, 0, 1, 1

    ).data

    return `#${[r, g, b]

      .map((channel) => channel.toString(16).padStart(2, "0"))

      .join("")}`

  } finally {

    element.remove()

  }

}


// ==========================================
// Workflow graph
// ==========================================

export function WorkflowGraph() {

  const workflow = useWorkflow()

  const { resolvedTheme } = useTheme()

  const componentId = useId()

  const [zoom, setZoom] = useState(100)

  const [rendered, setRendered] =

    useState<RenderedGraph | null>(null)


  const source = workflow.data?.workflow ?? ""

  const theme = resolvedTheme ?? "dark"


  // ==========================================
  // Render Mermaid asynchronously
  // ==========================================

  useEffect(() => {

    if (!source) return

    let cancelled = false


    async function renderGraph() {

      try {

        const background = getThemeColor(

          "--background",

          theme === "dark" ? "#09090b" : "#ffffff"

        )

        const foreground = getThemeColor(

          "--foreground",

          theme === "dark" ? "#fafafa" : "#18181b"

        )

        const muted = getThemeColor(

          "--muted",

          theme === "dark" ? "#27272a" : "#f4f4f5"

        )

        const border = getThemeColor(

          "--border",

          theme === "dark" ? "#3f3f46" : "#d4d4d8"

        )

        const primary = getThemeColor(

          "--primary",

          foreground

        )


        mermaid.initialize({

          startOnLoad: false,

          securityLevel: "strict",

          theme: "base",

          themeVariables: {

            darkMode: theme === "dark",

            background,

            primaryColor: muted,

            primaryTextColor: foreground,

            primaryBorderColor: border,

            secondaryColor: muted,

            tertiaryColor: background,

            tertiaryTextColor: foreground,

            lineColor: foreground,

            textColor: foreground,

            mainBkg: muted,

            nodeBorder: border,

            clusterBkg: background,

            clusterBorder: border,

            edgeLabelBackground: background,

            fontFamily: "inherit",

            fontSize: "13px"

          },

          flowchart: {

            htmlLabels: false,

            useMaxWidth: false,

            curve: "basis",

            nodeSpacing: 30,

            rankSpacing: 40,

            padding: 12

          }

        })


        const graphId =

          `agent-workflow-${componentId.replace(/[^a-zA-Z0-9]/g, "")}-${crypto.randomUUID()}`


        // Remove backend-supplied styling directives
        // so the graph inherits the website theme.

        const normalizedSource = source

          .replace(/%%\{[\s\S]*?\}%%/g, "")

          .split("\n")

          .filter((line) =>

            !/^\s*(classDef|style|linkStyle)\s/.test(line)

          )

          .join("\n")


        const { svg } = await mermaid.render(

          graphId,

          normalizedSource

        )


        if (!cancelled) {

          setRendered({

            source,

            theme,

            svg,

            error: null

          })

        }

        // The existing theme's primary color
        // is available for future graph highlights.

        void primary

      } catch (error) {

        if (!cancelled) {

          setRendered({

            source,

            theme,

            svg: "",

            error: getErrorMessage(error)

          })

        }

      }

    }


    void renderGraph()


    return () => {

      cancelled = true

    }

  }, [source, theme, componentId])


  const isCurrentGraph =

    rendered?.source === source &&

    rendered?.theme === theme


  const svg = isCurrentGraph

    ? rendered?.svg ?? ""

    : ""


  const renderError = isCurrentGraph

    ? rendered?.error

    : null


  const isRendering =

    Boolean(source) && !isCurrentGraph


  // ==========================================
  // Copy Mermaid source
  // ==========================================

  async function copyWorkflow() {

    if (!source) return

    try {

      await navigator.clipboard.writeText(source)

      toast.success("Mermaid workflow copied.")

    } catch {

      toast.error("Unable to copy workflow.")

    }

  }


  // ==========================================
  // Download workflow SVG
  // ==========================================

  function downloadWorkflow() {

    if (!svg) return

    const blob = new Blob(

      [svg],

      { type: "image/svg+xml;charset=utf-8" }

    )

    const url = URL.createObjectURL(blob)

    const anchor = document.createElement("a")

    anchor.href = url

    anchor.download = "agentic-rag-workflow.svg"

    document.body.appendChild(anchor)

    anchor.click()

    anchor.remove()

    window.setTimeout(() => {

      URL.revokeObjectURL(url)

    }, 1000)

    toast.success("Workflow SVG export prepared.")

  }


  return (

    <div className="space-y-3">

      {/* Workflow heading */}

      <div className="flex items-center justify-between">

        <div className="space-y-1">

          <h3 className="text-xs font-semibold">

            Agent workflow

          </h3>

          <p className="text-[11px] text-muted-foreground">

            LangGraph architecture

          </p>

        </div>

        <Button

          variant="ghost"

          size="icon"

          className="size-7"

          disabled={workflow.isFetching}

          aria-label="Refresh workflow"

          onClick={() => workflow.refetch()}

        >

          <RefreshCw
            aria-hidden="true"
            className={`size-3.5 ${
              workflow.isFetching ? "animate-spin" : ""
            }`}
          />

        </Button>

      </div>


      {/* Workflow toolbar */}

      <div className="flex flex-wrap items-center gap-1 rounded-lg border bg-muted/20 p-1">

        <Tooltip>

          <TooltipTrigger asChild>

            <Button

              variant="ghost"

              size="icon"

              className="size-7"

              disabled={!svg || zoom <= 50}

              aria-label="Zoom out"

              onClick={() => setZoom((value) =>

                Math.max(50, value - 25)

              )}

            >

              <ZoomOut aria-hidden="true" className="size-3.5" />

            </Button>

          </TooltipTrigger>

          <TooltipContent>Zoom out</TooltipContent>

        </Tooltip>


        <span className="min-w-10 text-center text-[11px] tabular-nums">

          {zoom}%

        </span>


        <Tooltip>

          <TooltipTrigger asChild>

            <Button

              variant="ghost"

              size="icon"

              className="size-7"

              disabled={!svg || zoom >= 200}

              aria-label="Zoom in"

              onClick={() => setZoom((value) =>

                Math.min(200, value + 25)

              )}

            >

              <ZoomIn aria-hidden="true" className="size-3.5" />

            </Button>

          </TooltipTrigger>

          <TooltipContent>Zoom in</TooltipContent>

        </Tooltip>


        <Button

          variant="ghost"

          size="icon"

          className="size-7"

          aria-label="Reset zoom"

          onClick={() => setZoom(100)}

        >

          <RotateCcw aria-hidden="true" className="size-3.5" />

        </Button>


        <div className="flex-1" />


        <Tooltip>

          <TooltipTrigger asChild>

            <Button

              variant="ghost"

              size="icon"

              className="size-7"

              disabled={!source}

              aria-label="Copy Mermaid source"

              onClick={copyWorkflow}

            >

              <Copy aria-hidden="true" className="size-3.5" />

            </Button>

          </TooltipTrigger>

          <TooltipContent>Copy Mermaid source</TooltipContent>

        </Tooltip>


        <Tooltip>

          <TooltipTrigger asChild>

            <Button

              variant="ghost"

              size="icon"

              className="size-7"

              disabled={!svg}

              aria-label="Download workflow SVG"

              onClick={downloadWorkflow}

            >

              <Download aria-hidden="true" className="size-3.5" />

            </Button>

          </TooltipTrigger>

          <TooltipContent>Download SVG</TooltipContent>

        </Tooltip>

      </div>


      {/* Loading state */}

      {(workflow.isLoading || isRendering) && (

        <div className="flex min-h-64 flex-col items-center justify-center gap-3 rounded-xl border">

          <Loader2 className="size-6 animate-spin text-muted-foreground" />

          <p className="text-xs text-muted-foreground">

            Rendering workflow...

          </p>

        </div>

      )}


      {/* Error state */}

      {(workflow.isError || renderError) && (

        <div className="space-y-3 rounded-xl border p-4">

          <AlertCircle className="size-5 text-destructive" />

          <p className="wrap-break-word text-xs text-muted-foreground">

            {renderError ??

              getErrorMessage(workflow.error)}

          </p>

          <Button

            variant="outline"

            size="sm"

            onClick={() => workflow.refetch()}

          >

            Refresh workflow

          </Button>

          {source && (

            <details>

              <summary className="cursor-pointer text-xs">

                View Mermaid source

              </summary>

              <pre className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap wrap-break-word text-[10px]">

                {source}

              </pre>

            </details>

          )}

        </div>

      )}


      {/* Workflow viewport */}

      {svg && (

        <div className="max-h-[65vh] overflow-auto rounded-xl border bg-background p-3">

          <div

            className="min-w-0 [&>svg]:block [&>svg]:h-auto [&>svg]:w-full [&>svg]:max-w-none"

            style={{

              width: `${zoom}%`

            }}

            dangerouslySetInnerHTML={{

              __html: svg

            }}

          />

        </div>

      )}


      {!source &&

        !workflow.isLoading &&

        !workflow.isError && (

          <p className="rounded-lg border p-4 text-center text-xs text-muted-foreground">

            Workflow definition unavailable.

          </p>

      )}


      <p className="text-[10px] leading-relaxed text-muted-foreground">

        This graph represents the complete agent architecture.

        The execution timeline shows the nodes actually executed

        for the selected response.

      </p>

    </div>

  )

}