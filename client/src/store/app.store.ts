import { create } from "zustand"


interface AppState {

  // State

  activeSessionId: string | null

  selectedDocumentId: string | null

  selectedMessageId: number | null

  sidebarOpen: boolean

  inspectorOpen: boolean


  // Actions

  setActiveSession: (
    sessionId: string | null
  ) => void

  setSelectedDocument: (
    documentId: string | null
  ) => void

  setSelectedMessage: (
    messageId: number | null
  ) => void

  setSidebarOpen: (
    open: boolean
  ) => void

  setInspectorOpen: (
    open: boolean
  ) => void

  toggleSidebar: () => void

  toggleInspector: () => void

  startNewChat: () => void

}


export const useAppStore = create<AppState>(

  (set) => ({

    // Default state
    activeSessionId: null,

    selectedDocumentId: null,

    selectedMessageId: null,

    sidebarOpen: true,

    inspectorOpen:
      typeof window !== "undefined" &&
      window.matchMedia("(min-width: 1280px)").matches,


    // Select session
    setActiveSession: (sessionId) =>

      set({

        activeSessionId: sessionId,
        selectedMessageId: null

      }),


    // Select document
    setSelectedDocument: (documentId) =>

      set({
        selectedDocumentId: documentId
      }),


    // Select assistant message
    setSelectedMessage: (messageId) =>

      set({
        selectedMessageId: messageId
      }),


    // Sidebar state
    setSidebarOpen: (open) =>

      set({
        sidebarOpen: open
      }),


    // Inspector state
    setInspectorOpen: (open) =>

      set({
        inspectorOpen: open
      }),


    // Toggle sidebar
    toggleSidebar: () =>

      set((state) => ({

        sidebarOpen: !state.sidebarOpen

      })),


    // Toggle inspector
    toggleInspector: () =>

      set((state) => ({

        inspectorOpen: !state.inspectorOpen

      })),


    // Start new conversation
    startNewChat: () =>

      set({

        activeSessionId: null,
        selectedDocumentId: null,
        selectedMessageId: null

      })

  })

)