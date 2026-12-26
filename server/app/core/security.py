import secrets

from fastapi import Request

from fastapi.responses import JSONResponse

from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings


class APIAuthenticationMiddleware(BaseHTTPMiddleware):

    PUBLIC_PATHS = {
        "/health"
    }

    async def dispatch(self, request: Request, call_next):

        if not settings.API_AUTH_ENABLED:

            return await call_next(request)

        if request.method == "OPTIONS":

            return await call_next(request)

        if request.url.path in self.PUBLIC_PATHS:

            return await call_next(request)

        authorization = request.headers.get(
            "Authorization", ""
        )

        scheme, _, token = authorization.partition(" ")

        expected_token = (
            settings.API_ACCESS_TOKEN.get_secret_value()
        )

        valid = (
            scheme.lower() == "bearer"
            and bool(token)
            and bool(expected_token)
            and secrets.compare_digest(
                token.encode("utf-8"),
                expected_token.encode("utf-8")
            )
        )

        if not valid:

            return JSONResponse(

                status_code=401,

                content={
                    "detail": "Authentication required."
                },

                headers={
                    "WWW-Authenticate": "Bearer"
                }

            )

        return await call_next(request)