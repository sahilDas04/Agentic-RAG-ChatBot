from time import perf_counter

from uuid import uuid4

from fastapi import Request

from starlette.middleware.base import BaseHTTPMiddleware

from app.core.logging import logger


class SecurityHeadersMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):

        response = await call_next(request)

        response.headers["X-Content-Type-Options"] = (
            "nosniff"
        )

        response.headers["X-Frame-Options"] = (
            "DENY"
        )

        response.headers["Referrer-Policy"] = (
            "no-referrer"
        )

        response.headers["Cache-Control"] = (
            "no-store"
        )

        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):

        request_id = str(uuid4())

        request.state.request_id = request_id

        started_at = perf_counter()

        try:

            response = await call_next(request)

        except Exception:

            logger.exception(
                "Request failed | id=%s",
                request_id
            )

            raise

        duration_ms = (
            perf_counter() - started_at
        ) * 1000

        response.headers["X-Request-ID"] = request_id

        response.headers["X-Process-Time-MS"] = (
            f"{duration_ms:.2f}"
        )

        route = request.scope.get("route")

        route_path = getattr(
            route,
            "path",
            "<unmatched>"
        )

        logger.info(

            "%s %s | status=%s | duration=%.2fms | id=%s",

            request.method,

            route_path,

            response.status_code,

            duration_ms,

            request_id

        )

        return response