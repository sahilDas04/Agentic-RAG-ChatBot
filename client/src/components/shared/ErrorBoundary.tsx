import {

  Component,

  type ReactNode,

  type ErrorInfo

} from "react"

import {

  AlertTriangle,

  RefreshCw,

  RotateCcw

} from "lucide-react"

import { Button } from "@/components/ui/button"


interface ErrorBoundaryProps {

  children: ReactNode

  title?: string

}


interface ErrorBoundaryState {

  hasError: boolean

  error: Error | null

}


export class ErrorBoundary extends Component<

  ErrorBoundaryProps,

  ErrorBoundaryState

> {

  constructor(props: ErrorBoundaryProps) {

    super(props)

    this.state = {

      hasError: false,

      error: null

    }

  }


  static getDerivedStateFromError(

    error: Error

  ): ErrorBoundaryState {

    return {

      hasError: true,

      error

    }

  }


  componentDidCatch(

    error: Error,

    errorInfo: ErrorInfo

  ) {

    if (import.meta.env.DEV) {

      console.error(

        "Application rendering error:",

        error,

        errorInfo

      )

    }

  }


  resetError = () => {

    this.setState({

      hasError: false,

      error: null

    })

  }


  reloadApplication = () => {

    window.location.reload()

  }


  render() {

    if (!this.state.hasError) {

      return this.props.children

    }


    return (

      <div

        role="alert"

        className="flex min-h-48 flex-col items-center justify-center gap-4 rounded-xl border bg-background p-6 text-center"

      >

        <div className="flex size-12 items-center justify-center rounded-xl bg-muted">

          <AlertTriangle className="size-6 text-muted-foreground" />

        </div>


        <div className="space-y-2">

          <h2 className="text-sm font-semibold">

            {this.props.title ?? "Something went wrong"}

          </h2>

          <p className="max-w-sm text-xs leading-relaxed text-muted-foreground">

            An unexpected error occurred while displaying

            this component. Try again or reload the application.

          </p>

        </div>


        {import.meta.env.DEV && this.state.error && (

          <pre className="max-h-40 max-w-full overflow-auto whitespace-pre-wrap wrap-break-word rounded-md bg-muted p-3 text-left text-xs">

            {this.state.error.message}

          </pre>

        )}


        <div className="flex flex-wrap justify-center gap-2">

          <Button

            variant="outline"

            size="sm"

            onClick={this.resetError}

          >

            <RotateCcw className="mr-2 size-3.5" />

            Try again

          </Button>


          <Button

            size="sm"

            onClick={this.reloadApplication}

          >

            <RefreshCw className="mr-2 size-3.5" />

            Reload

          </Button>

        </div>

      </div>

    )

  }

}