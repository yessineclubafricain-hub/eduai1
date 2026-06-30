from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    app_name: str = "EduAI"
    debug: bool = False
    secret_key: str = "change-me"

    # Database
    database_url: str = "postgresql+asyncpg://postgres:password@localhost:5432/eduai"

    # Groq LLM (free)
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    # Embeddings (local, free)
    embedding_model: str = "all-MiniLM-L6-v2"

    # ChromaDB (local, free)
    chroma_persist_dir: str = "./chroma_db"

    # File storage
    upload_dir: str = "./uploads"
    max_file_size_mb: int = 20

    # RAG
    chunk_size: int = 500
    chunk_overlap: int = 50
    retriever_top_k: int = 5

    # JWT
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    # Email (Gmail SMTP)
    gmail_address: str = ""
    gmail_app_password: str = ""
    frontend_url: str = "http://localhost:5173"

    # Token expiry
    email_verify_expire_hours: int = 24
    password_reset_expire_minutes: int = 30

    # Google OAuth
    google_client_id:     str = ""
    google_client_secret: str = ""
    google_redirect_uri:  str = "http://localhost:8000/api/auth/google/callback"

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache
def get_settings() -> Settings:
    """Return cached settings — reads .env once at startup."""
    return Settings()


settings = get_settings()