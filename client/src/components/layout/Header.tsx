import { useQuery } from "@tanstack/react-query"

import {
  PanelRight,
  Bot,
  Circle
} from "lucide-react"

import { Button } from "@/components/ui/button"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { Separator } from "@/components/ui/separator"

import {
  Tooltip,
  TooltipContent,
  TooltipTrigger
} from "@/components/ui/tooltip"

import { ThemeToggle } from "@/components/shared/ThemeToggle"

import { useAppStore } from "@/store/app.store"

import api from "@/services/api"


interface HealthResponse {
  status: string
  application: string
  version: string
}


interface HeaderProps {
  onToggleInspector: () => void
}


export function Header({
  onToggleInspector
}: HeaderProps) {

  const inspectorOpen = useAppStore(
    (state) => state.inspectorOpen
  )

  const health = useQuery({

    queryKey: ["backend-health"],

    queryFn: async () => {

      const response =
        await api.get<HealthResponse>("/health")

      return response.data

    },

    refetchInterval: 30000,

    retry: false

  })

  const connected =
    health.isSuccess &&
    health.data.status === "healthy"


  return (

    <header className="flex h-14 shrink-0 items-center justify-between gap-2 border-b bg-background px-3 sm:px-4">

      {/* Left section */}

      <div className="flex min-w-0 items-center gap-2">

        <SidebarTrigger />

        <Separator
          orientation="vertical"
          className="mr-1 data-[orientation=vertical]:h-5"
        />

        <Bot className="hidden size-5 sm:block" />

        <h1 className="truncate text-sm font-semibold sm:text-base">
          Agentic RAG
        </h1>

      </div>


      {/* Right section */}

      <div className="flex shrink-0 items-center gap-1">

        <Tooltip>

          <TooltipTrigger asChild>

            <div className="flex items-center gap-1.5 px-2">

              <Circle
                className={`size-2 fill-current ${
                  health.isPending
                    ? "text-amber-500"
                    : connected
                      ? "text-emerald-500"
                      : "text-red-500"
                }`}
              />

              <span className="hidden text-xs text-muted-foreground sm:inline">

                {health.isPending
                  ? "Connecting"
                  : connected
                    ? "Connected"
                    : "Disconnected"
                }

              </span>

            </div>

          </TooltipTrigger>

          <TooltipContent>

            {connected
              ? "FastAPI backend connected"
              : health.isPending
                ? "Checking backend connection"
                : "Backend unavailable"
            }

          </TooltipContent>

        </Tooltip>

        <ThemeToggle />

        <Tooltip>

          <TooltipTrigger asChild>

            <Button
              variant="ghost"
              size="icon"
              aria-label="Toggle agent inspector"
              aria-pressed={inspectorOpen}
              onClick={onToggleInspector}
            >

              <PanelRight aria-hidden="true" className="size-4" />

            </Button>

          </TooltipTrigger>

          <TooltipContent>
            Toggle Agent Inspector
          </TooltipContent>

        </Tooltip>

      </div>

    </header>

  )
}