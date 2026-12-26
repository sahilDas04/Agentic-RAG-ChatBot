from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database.database import init_db
from app.routes import (
    upload,
    chat,
    documents
)


# Application lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):

    init_db()

    print("Database initialized successfully.")

    yield


# FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Agentic RAG - Intelligent "
        "Document Assistant"
    ),
    debug=settings.DEBUG,
    lifespan=lifespan
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,

    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],

    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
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