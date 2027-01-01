from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal
from pydantic import SecretStr, model_validator

class Settings(BaseSettings):

    # Google Gemini Configration
    GOOGLE_API_KEY: str
    LLM_MODEL: str = "gemini-3.5-flash-lite"

    # Embedding Configration
    EMBEDDING_MODEL: str = (
        'sentence-tranformers/all-MiniLM-L6-v2'
    )

    # Storage Configuration
    CHROMA_PATH: str = "storage/chroma"
    UPLOAD_PATH: str = "storage/uploads"
    DATABASE_URL: str = "sqlite:///./storage/agentic_rag.db"
    COLLECTION_NAME: str = "agentic_rag"
    MAX_UPLOAD_SIZE_MB: int = 25

    # Document Processing
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200

    # Retrieval Configuration
    TOP_K: int = 5
    SIMILARITY_THRESHOLD: float = 0.30

    # Agent Configuration
    MAX_RETRIES: int = 2
    TEMPERATURE: float = 0.0

    # Application Configuration
    APP_NAME: str = "Agentic RAG"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Environment Configuration
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )
    
    # Supabase Cloud Configuration
    SUPABASE_URL: str = ""
    SUPABASE_SECRET_KEY: SecretStr = SecretStr("")
    SUPABASE_BUCKET: str = "documents"
    SUPABASE_DATABASE_URL: SecretStr = SecretStr("")

    # Production environment
    ENVIRONMENT: Literal[
        "development",
        "production",
        "testing"
    ] = "development"

    HOST: str = "0.0.0.0"

    PORT: int = 8000

    LOG_LEVEL: str = "INFO"


    # CORS configuration
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ]

    # Embedding Provider Configuration
    EMBEDDING_PROVIDER: str = "huggingface"

    # Gemini Embedding Configuration
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    GEMINI_EMBEDDING_DIMENSIONS: int = 768
    GEMINI_EMBEDDING_BATCH_SIZE: int = 16
    GEMINI_EMBEDDING_MAX_RETRIES: int = 2
    GEMINI_EMBEDDING_TIMEOUT: int = 60

    # Gemini Embedding Task Types
    GEMINI_DOCUMENT_TASK_TYPE: str = "RETRIEVAL_DOCUMENT"
    GEMINI_QUERY_TASK_TYPE: str = "RETRIEVAL_QUERY"


    # API security
    API_AUTH_ENABLED: bool = False

    API_ACCESS_TOKEN: SecretStr = SecretStr("")

    # Rate limiting
    RATE_LIMIT_ENABLED: bool = True

    DEFAULT_RATE_LIMIT: str = "120/minute"

    CHAT_RATE_LIMIT: str = "10/minute"

    UPLOAD_RATE_LIMIT: str = "5/minute"

    # Gemini Retrieval Configuration
    GEMINI_SIMILARITY_THRESHOLD: float = 0.70

    # Vector Database Provider
    VECTOR_STORE_PROVIDER: str = "chroma"

    # PostgreSQL pgvector Configuration
    PGVECTOR_DIMENSIONS: int = 768
    PGVECTOR_DISTANCE_METRIC: str = "cosine"
    # PostgreSQL Vector Store Configuration
    PGVECTOR_INSERT_BATCH_SIZE: int = 100

    # Database Provider Configuration
    DATABASE_PROVIDER: str = "sqlite"
    DOCUMENT_PROCESSOR_ENABLED: bool = False

    # PostgreSQL Connection Pool Configuration
    POSTGRES_POOL_SIZE: int = 2
    POSTGRES_MAX_OVERFLOW: int = 1
    POSTGRES_POOL_TIMEOUT: int = 30
    POSTGRES_POOL_RECYCLE: int = 300
    POSTGRES_CONNECT_TIMEOUT: int = 15

    # Document Storage Provider
    STORAGE_PROVIDER: str = "local"

    # Supabase Storage Configuration
    SUPABASE_STORAGE_PREFIX: str = "uploads"

    # Document Failure Recovery
    DOCUMENT_RECOVERY_MIN_AGE_MINUTES: int=60
    DOCUMENT_RECOVERY_BATCH_SIZE: int = 20

    @model_validator(mode="after")
    def validate_production_settings(self):

        if self.ENVIRONMENT == "production":

            if self.DEBUG:
                raise ValueError(
                    "DEBUG must be False in production."
                )

            if not self.API_AUTH_ENABLED:
                raise ValueError(
                    "API authentication must be enabled."
                )

            token = self.API_ACCESS_TOKEN.get_secret_value()

            if len(token) < 32:
                raise ValueError(
                    "Production API token must contain "
                    "at least 32 characters."
                )

            if not self.CORS_ORIGINS:
                raise ValueError(
                    "Production CORS origins are required."
                )

            if "*" in self.CORS_ORIGINS:
                raise ValueError(
                    "Wildcard CORS origins are not allowed."
                )

            if not all(
                origin.startswith("https://")
                for origin in self.CORS_ORIGINS
            ):
                raise ValueError(
                    "Production origins must use HTTPS."
                )

        return self

settings = Settings()
