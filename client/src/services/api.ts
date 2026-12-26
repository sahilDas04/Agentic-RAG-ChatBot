import axios from "axios"


const api = axios.create({

  baseURL:
    import.meta.env.VITE_API_URL ||
    "http://127.0.0.1:8000",

  timeout: 300000,

  headers: {
    Accept: "application/json"
  }

})

// FastAPI error response

interface ValidationError {

  loc: (string | number)[]
  msg: string
  type: string

}


interface APIErrorResponse {

  detail?: string | ValidationError[]

}

// Extract readable error message

export function getErrorMessage(
  error: unknown
): string {

  if (
    axios.isAxiosError<APIErrorResponse>(error)
  ) {

    if (error.code === "ECONNABORTED") {

      return (
        "Request timed out. " +
        "Please check the operation before retrying."
      )

    }

    if (!error.response) {

      return (
        "Unable to connect to the backend. " +
        "Make sure FastAPI is running."
      )

    }

    const detail = error.response.data?.detail

    if (typeof detail === "string") {

      return detail

    }

    if (Array.isArray(detail)) {

      return detail
        .map((item) => item.msg)
        .join(", ")

    }

    return error.message

  }

  if (error instanceof Error) {

    return error.message

  }

  return "An unexpected error occurred."

}


export default api