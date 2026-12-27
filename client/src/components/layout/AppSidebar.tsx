import { useState } from "react"
import {
  Bot,
  Plus,
  MessageSquare,
  FileText,
  Database,
  ChevronsUpDown,
  CircleHelp,
  FolderOpen,
  Trash2
} from "lucide-react"
import { useIsMutating } from "@tanstack/react-query"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"

import {
  Avatar,
  AvatarFallback
} from "@/components/ui/avatar"

import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger
} from "@/components/ui/dropdown-menu"

import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuAction,
  SidebarMenuItem,
  SidebarRail,
  SidebarSeparator,
  useSidebar
} from "@/components/ui/sidebar"

import { useSessions, useDeleteSession } from "@/hooks/useSessions"
import { useDocuments } from "@/hooks/useDocuments"

import { useAppStore } from "@/store/app.store"


import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle
} from "@/components/ui/alert-dialog"


interface AppSidebarProps {
  onManageDocuments: () => void
}

export function AppSidebar({
  onManageDocuments
}: AppSidebarProps) {

  const { isMobile, setOpenMobile } = useSidebar()

  const sessions = useSessions()
  const deleteSession = useDeleteSession()
  const [sessionToDelete, setSessionToDelete] = useState<string | null>(null)
  const documents = useDocuments()

  const isBusy = useIsMutating() > 0

  const activeSessionId = useAppStore(
    (state) => state.activeSessionId
  )

  const selectedDocumentId = useAppStore(
    (state) => state.selectedDocumentId
  )

  const setActiveSession = useAppStore(
    (state) => state.setActiveSession
  )

  const setSelectedDocument = useAppStore(
    (state) => state.setSelectedDocument
  )

  const startNewChat = useAppStore(
    (state) => state.startNewChat
  )


  function closeMobileSidebar() {

    if (isMobile) {
      setOpenMobile(false)
    }

  }


  return (

    <>
    <Sidebar collapsible="icon">

      {/* Application branding */}

      <SidebarHeader className="gap-3 p-3">

        <SidebarMenu>

          <SidebarMenuItem>

            <SidebarMenuButton size="lg">

              <div className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground">

                <Bot className="size-5" />

              </div>

              <div className="grid flex-1 text-left text-sm leading-tight">

                <span className="truncate font-semibold">
                  Agentic RAG
                </span>

                <span className="truncate text-xs text-muted-foreground">
                  AI Document Workspace
                </span>

              </div>

            </SidebarMenuButton>

          </SidebarMenuItem>

        </SidebarMenu>


        {/* New chat */}

        <SidebarMenu>

          <SidebarMenuItem>

            <SidebarMenuButton
              tooltip="New chat"
              disabled={isBusy}
              className="bg-primary text-primary-foreground hover:bg-primary/90 hover:text-primary-foreground"
              onClick={() => {

                startNewChat()
                closeMobileSidebar()

              }}
            >

              <Plus />

              <span>New chat</span>

            </SidebarMenuButton>

          </SidebarMenuItem>

        </SidebarMenu>

      </SidebarHeader>

      <SidebarSeparator />


      <SidebarContent>

        {/* Chat sessions */}

        <SidebarGroup>

          <SidebarGroupLabel>
            Recent chats
          </SidebarGroupLabel>

          <SidebarGroupContent>

            <SidebarMenu>

              {sessions.isLoading && (

                <div className="space-y-2 p-2 group-data-[collapsible=icon]:hidden">

                  <Skeleton className="h-8 w-full" />
                  <Skeleton className="h-8 w-full" />
                  <Skeleton className="h-8 w-full" />

                </div>

              )}

              {sessions.isError && (

                <div className="space-y-2 p-2 group-data-[collapsible=icon]:hidden">

                  <p className="text-xs text-destructive">
                    Unable to load sessions.
                  </p>

                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => sessions.refetch()}
                  >
                    Retry
                  </Button>

                </div>

              )}

              {sessions.isSuccess &&
                sessions.data.length === 0 && (

                  <p className="px-2 py-3 text-xs text-muted-foreground group-data-[collapsible=icon]:hidden">
                    No conversations yet.
                  </p>

              )}

              {sessions.data?.map((session) => (

                <SidebarMenuItem key={session.id}>

                  <SidebarMenuButton

                    tooltip={session.title}
                    disabled={isBusy}

                    isActive={
                      activeSessionId === session.id
                    }

                    onClick={() => {

                      setActiveSession(session.id)
                      closeMobileSidebar()

                    }}

                  >

                    <MessageSquare />

                    <span className="truncate">
                      {session.title}
                    </span>

                  </SidebarMenuButton>

                  <SidebarMenuAction
                    showOnHover={!isMobile}
                    aria-label={`Delete conversation ${session.title}`}
                    disabled={isBusy || deleteSession.isPending}
                    onClick={() => setSessionToDelete(session.id)}
                  >
                    <Trash2 aria-hidden="true" className="size-4" />
                  </SidebarMenuAction>

                </SidebarMenuItem>

              ))}

            </SidebarMenu>

          </SidebarGroupContent>

        </SidebarGroup>

        <SidebarSeparator />


        {/* Documents */}

        <SidebarGroup>

          <SidebarGroupLabel>
            <SidebarMenuItem>

  <SidebarMenuButton

    tooltip="Manage documents"

    onClick={() => {

      closeMobileSidebar()

      onManageDocuments()

    }}

  >

    <FolderOpen />

    <span>Manage documents</span>

  </SidebarMenuButton>

</SidebarMenuItem>
          </SidebarGroupLabel>

          <SidebarGroupContent>

            <SidebarMenu>

              <SidebarMenuItem>

                <SidebarMenuButton

                  tooltip="All documents"
                  disabled={isBusy}

                  isActive={
                    selectedDocumentId === null
                  }

                  onClick={() => {

                    setSelectedDocument(null)
                    closeMobileSidebar()

                  }}

                >

                  <Database />

                  <span>All documents</span>

                </SidebarMenuButton>

              </SidebarMenuItem>

              {documents.isLoading && (

                <div className="space-y-2 p-2 group-data-[collapsible=icon]:hidden">

                  <Skeleton className="h-8 w-full" />
                  <Skeleton className="h-8 w-full" />

                </div>

              )}

              {documents.isError && (

                <div className="space-y-2 p-2 group-data-[collapsible=icon]:hidden">

                  <p className="text-xs text-destructive">
                    Unable to load documents.
                  </p>

                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => documents.refetch()}
                  >
                    Retry
                  </Button>

                </div>

              )}

              {documents.isSuccess &&
                documents.data.length === 0 && (

                  <p className="px-2 py-3 text-xs text-muted-foreground group-data-[collapsible=icon]:hidden">
                    No documents indexed yet.
                  </p>

              )}

              {documents.data?.map((document) => (

                <SidebarMenuItem key={document.id}>

                  <SidebarMenuButton

                    tooltip={document.file_name}

                    disabled={
                      isBusy ||
                      document.status !== "ready"
                    }

                    isActive={
                      selectedDocumentId === document.id
                    }

                    onClick={() => {

                      setSelectedDocument(document.id)
                      closeMobileSidebar()

                    }}

                  >

                    <FileText />

                    <span className="truncate">
                      {document.file_name}
                    </span>

                  </SidebarMenuButton>

                </SidebarMenuItem>

              ))}

            </SidebarMenu>

          </SidebarGroupContent>

        </SidebarGroup>

      </SidebarContent>


      {/* Workspace footer */}

      <SidebarFooter>

        <SidebarMenu>

          <SidebarMenuItem>

            <DropdownMenu>

              <DropdownMenuTrigger asChild>

                <SidebarMenuButton size="lg">

                  <Avatar className="size-8 rounded-lg">

                    <AvatarFallback className="rounded-lg">
                      AI
                    </AvatarFallback>

                  </Avatar>

                  <div className="grid flex-1 text-left text-sm leading-tight">

                    <span className="truncate font-semibold">
                      Local Workspace
                    </span>

                    <span className="truncate text-xs text-muted-foreground">
                      Agentic RAG v1.0
                    </span>

                  </div>

                  <ChevronsUpDown className="ml-auto size-4" />

                </SidebarMenuButton>

              </DropdownMenuTrigger>

              <DropdownMenuContent
                side="top"
                align="start"
                className="w-56"
              >

                <DropdownMenuItem asChild>

                  <a
                    href={`${(
                      import.meta.env.VITE_API_URL ||
                      "http://127.0.0.1:8000"
                    ).replace(/\/$/, "")}/docs`}
                    target="_blank"
                    rel="noreferrer"
                  >

                    <CircleHelp className="mr-2 size-4" />

                    API Documentation

                  </a>

                </DropdownMenuItem>

              </DropdownMenuContent>

            </DropdownMenu>

          </SidebarMenuItem>

        </SidebarMenu>

      </SidebarFooter>

      <SidebarRail />

    </Sidebar>

    <AlertDialog
      open={sessionToDelete !== null}
      onOpenChange={(open) => {
        if (!open && !deleteSession.isPending) {
          setSessionToDelete(null)
        }
      }}
    >
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete conversation?</AlertDialogTitle>
          <AlertDialogDescription>
            This will permanently delete the conversation and its saved
            messages and execution history. Your uploaded documents will
            not be deleted.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={deleteSession.isPending}>
            Cancel
          </AlertDialogCancel>
          <AlertDialogAction
            disabled={isBusy || deleteSession.isPending}
            onClick={(event) => {
              event.preventDefault()
              if (!sessionToDelete || isBusy || deleteSession.isPending) return
              deleteSession.mutate(sessionToDelete, {
                onSuccess: () => setSessionToDelete(null)
              })
            }}
          >
            {deleteSession.isPending ? "Deleting..." : "Delete conversation"}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
    </>

  )
}