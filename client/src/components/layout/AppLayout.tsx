import {
  useState,
  useSyncExternalStore
} from "react"

import {

  SkipToContent

} from "@/components/shared/SkipToContent"

import {
  DocumentManager
} from "@/components/documents/DocumentManager"

import {
  SidebarProvider,
  SidebarInset
} from "@/components/ui/sidebar"

import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle
} from "@/components/ui/sheet"

import {
  TooltipProvider
} from "@/components/ui/tooltip"

import { AppSidebar } from "@/components/layout/AppSidebar"
import { Header } from "@/components/layout/Header"

import { ChatWindow } from "@/components/chat/ChatWindow"

import {
  AgentInspector
} from "@/components/agent/AgentInspector"

import { useAppStore } from "@/store/app.store"


// Desktop breakpoint

const DESKTOP_QUERY = "(min-width: 1280px)"


function subscribe(callback: () => void) {

  const mediaQuery = window.matchMedia(DESKTOP_QUERY)

  mediaQuery.addEventListener("change", callback)

  return () => {

    mediaQuery.removeEventListener("change", callback)

  }

}


function getSnapshot() {

  return window.matchMedia(DESKTOP_QUERY).matches

}


function getServerSnapshot() {

  return false

}


function useDesktopLayout() {

  return useSyncExternalStore(
    subscribe,
    getSnapshot,
    getServerSnapshot
  )

}


// ==========================================
// Application layout
// ==========================================

export function AppLayout() {

  const isDesktop = useDesktopLayout()

  const sidebarOpen = useAppStore(
    (state) => state.sidebarOpen
  )

  const setSidebarOpen = useAppStore(
    (state) => state.setSidebarOpen
  )

  const inspectorOpen = useAppStore(
    (state) => state.inspectorOpen
  )

  const setInspectorOpen = useAppStore(
    (state) => state.setInspectorOpen
  )

  const toggleInspector = useAppStore(
    (state) => state.toggleInspector
  )

  const [documentManagerOpen, setDocumentManagerOpen] =
  useState(false)


  return (

    <TooltipProvider delayDuration={200}>

      <SidebarProvider

        open={sidebarOpen}

        onOpenChange={setSidebarOpen}

        className="h-svh min-h-0 w-full overflow-hidden"

      >

        <SkipToContent />

        {/* Left sidebar */}

        <AppSidebar

          onManageDocuments={() =>
            setDocumentManagerOpen(true)
          }

        />


        {/* Main application */}

        <SidebarInset

          id="main-content"

          tabIndex={-1}

          className="min-h-0 min-w-0 overflow-hidden"

        >

          <Header
            onToggleInspector={toggleInspector}
          />


          <div className="flex min-h-0 min-w-0 flex-1 overflow-hidden">

            {/* Central chat */}

            <ChatWindow />


            {/* Desktop agent inspector */}

            {isDesktop && inspectorOpen && (

              <aside className="h-full w-[320px] shrink-0 overflow-hidden border-l 2xl:w-[360px]">

                <AgentInspector />

              </aside>

            )}

          </div>

        </SidebarInset>


        {/* Tablet and mobile agent inspector */}

        {!isDesktop && (

          <Sheet

            open={inspectorOpen}

            onOpenChange={setInspectorOpen}

          >

            <SheetContent

              side="right"

              className="flex w-[90vw] max-w-[400px] flex-col gap-0 p-0 sm:max-w-[400px]"

            >

              <SheetHeader className="sr-only">

                <SheetTitle>
                  Agent Inspector
                </SheetTitle>

                <SheetDescription>

                  Inspect agent execution details
                  and the LangGraph workflow.

                </SheetDescription>

              </SheetHeader>

              <div className="min-h-0 flex-1 overflow-hidden">

                <AgentInspector />

              </div>

            </SheetContent>

          </Sheet>

        )}

        <DocumentManager

          open={documentManagerOpen}

          onOpenChange={setDocumentManagerOpen}

        />

      </SidebarProvider>

    </TooltipProvider>

  )
}