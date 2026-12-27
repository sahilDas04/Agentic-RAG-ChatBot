import { AppLayout } from "@/components/layout/AppLayout"

import {
  ErrorBoundary
} from "@/components/shared/ErrorBoundary"


export default function App() {

  return (

    <ErrorBoundary>

      <AppLayout />

    </ErrorBoundary>

  )

}