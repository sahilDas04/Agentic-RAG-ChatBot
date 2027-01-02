import { StrictMode } from "react"
import { createRoot } from "react-dom/client"
import AccessGate from "./components/AccessGate";
import {
  QueryClient,
  QueryClientProvider
} from "@tanstack/react-query"

import { ThemeProvider } from "next-themes"
import { Toaster } from "@/components/ui/sonner"

import App from "./App"
import "./index.css"


const queryClient = new QueryClient({

  defaultOptions: {

    queries: {

      staleTime: 30_000,

      gcTime: 5 * 60_000,

      retry: 1,

      refetchOnWindowFocus: false,

      refetchOnReconnect: true

    },

    mutations: {

      retry: false

    }

  }

})


createRoot(
  document.getElementById("root")!
).render(
  <StrictMode>

    <ThemeProvider
      attribute="class"
      defaultTheme="dark"
      enableSystem
    >

      <QueryClientProvider client={queryClient}>

        <AccessGate>
          <App />
        </AccessGate>

        <Toaster
          position="top-right"
          richColors
          closeButton
        />

      </QueryClientProvider>

    </ThemeProvider>

  </StrictMode>
)