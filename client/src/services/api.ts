
import axios from "axios"

import {
  API_BASE_URL,
  getAccessToken,
} from "./api-auth";

const api = axios.create({

  baseURL: API_BASE_URL,

  timeout: 300000,

  headers: {
    Accept: "application/json"
  }

})

// API authentication request interceptor

api.interceptors.request.use((config) => {

  const token = getAccessToken();

  const baseURL = new URL(
    config.baseURL || API_BASE_URL,
    window.location.origin
  );

  const requestURL = new URL(
    config.url || "",
    baseURL
  );

  const allowedOrigin = new URL(
    API_BASE_URL,
    window.location.origin
  ).origin;

  if (token && requestURL.origin === allowedOrigin) {

    config.headers.set(
      "Authorization",
      `Bearer ${token}`
    );

  }

  return config;

});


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
