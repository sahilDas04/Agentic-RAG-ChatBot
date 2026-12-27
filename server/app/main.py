from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from app.config import settings
from app.database.database import init_db
from app.routes import (
    upload,
    chat,
    documents
)
from app.core.security import (
    APIAuthenticationMiddleware
)
from app.core.rate_limit import limiter
from app.core.logging import (
    configure_logging,
    logger
)
from app.core.middleware import (
    SecurityHeadersMiddleware,
    RequestLoggingMiddleware
)
from app.core.storage import initialize_storage

# Application lifespan

@asynccontextmanager
async def lifespan(app: FastAPI):

    configure_logging()

    logger.info("Application starting.")

    initialize_storage()

    init_db()

    logger.info("Database initialized.")

    yield

    logger.info("Application shutting down.")


# FastAPI application

app = FastAPI(

    title=settings.APP_NAME,

    version=settings.APP_VERSION,

    debug=settings.DEBUG,

    lifespan=lifespan,

    docs_url=(
        "/docs"
        if settings.ENVIRONMENT != "production"
        else None
    ),

    redoc_url=(
        "/redoc"
        if settings.ENVIRONMENT != "production"
        else None
    ),

    openapi_url=(
        "/openapi.json"
        if settings.ENVIRONMENT != "production"
        else None
    )

)


# Rate limiting

app.state.limiter = limiter

app.add_exception_handler(

    RateLimitExceeded,

    _rate_limit_exceeded_handler

)

app.add_middleware(
    SlowAPIMiddleware
)


# Authentication

app.add_middleware(
    APIAuthenticationMiddleware
)


# Request logging

app.add_middleware(
    RequestLoggingMiddleware
)


# Security headers

app.add_middleware(
    SecurityHeadersMiddleware
)


# CORS — register last

app.add_middleware(

    CORSMiddleware,

    allow_origins=settings.CORS_ORIGINS,

    allow_credentials=False,

    allow_methods=[
        "GET",
        "POST",
        "DELETE",
        "OPTIONS"
    ],

    allow_headers=[
        "Authorization",
        "Content-Type"
    ],

    expose_headers=[
        "X-Request-ID",
        "X-Process-Time-MS"
    ]

)


# Global exception handling

@app.exception_handler(Exception)
async def global_exception_handler(
    request: Request,
    exc: Exception
):

    request_id = getattr(
        request.state,
        "request_id",
        "unknown"
    )

    logger.error(

        "Unhandled application error | id=%s",

        request_id,

        exc_info=(
            type(exc),
            exc,
            exc.__traceback__
        )

    )

    return JSONResponse(

        status_code=500,

        content={
            "detail": "An internal server error occurred.",
            "request_id": request_id
        }

    )


# Register API routers

app.include_router(upload.router)

app.include_router(chat.router)

app.include_router(documents.router)


# Root endpoint

@app.get("/", tags=["System"])
def root():

    return {
        "message": "Welcome to Agentic RAG API",
        "version": settings.APP_VERSION,
        "status": "running"
    }


# Health endpoint

@app.get("/health", tags=["System"])
def health_check():

    return {
        "status": "healthy",
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


# Configuration endpoint

@app.get("/api/config", tags=["System"])
def get_config():

    return {
        "llm_model": settings.LLM_MODEL,
        "embedding_model": settings.EMBEDDING_MODEL,

        "chunk_size": settings.CHUNK_SIZE,
        "chunk_overlap": settings.CHUNK_OVERLAP,

        "top_k": settings.TOP_K,

        "similarity_threshold": (
            settings.SIMILARITY_THRESHOLD
        ),

        "max_retries": settings.MAX_RETRIES,

        "max_upload_size_mb": (
            settings.MAX_UPLOAD_SIZE_MB
        )
    }