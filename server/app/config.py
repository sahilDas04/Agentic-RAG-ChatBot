from pydantic_settings import BaseSettings, SettingsConfigDict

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

settings = Settings()