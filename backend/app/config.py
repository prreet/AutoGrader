"""
Configuration Management for AI Autograding System
Loads environment variables and provides centralized config access
"""

from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # API Keys
    groq_api_key: str
    google_application_credentials: str
    google_cloud_project: str
    document_ai_processor_id: str
    document_ai_location: str = "us"
    
    # Azure MSAL
    azure_client_id: str
    azure_client_secret: str
    azure_tenant_id: str
    azure_redirect_uri: str = "http://localhost:8000/auth/callback"
    
    # Google Drive
    google_drive_credentials: str
    
    # Application
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    cors_origins: str = "http://localhost:3000,http://localhost:5173"
    
    # RAG Settings
    embedding_model: str = "intfloat/e5-large-v2"
    top_k_retrieval: int = 5
    chunk_size: int = 500
    chunk_overlap: int = 50
    
    # Grading Settings
    llm_temperature: float = 0.2
    llm_max_tokens: int = 1000
    grading_model: str = "llama-3.1-70b-versatile"
    
    # Rate Limiting
    groq_rpm_limit: int = 30
    groq_rpd_limit: int = 14400
    document_ai_qpm_limit: int = 60
    
    # Storage Paths
    vector_store_path: str = "./data/vector_store"
    cache_dir: str = "./data/cache"
    export_dir: str = "./data/exports"
    
    # Cache
    use_in_memory_cache: bool = True
    redis_url: str | None = None
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins string into list"""
        return [origin.strip() for origin in self.cors_origins.split(",")]
    
    def ensure_directories(self):
        """Create necessary directories if they don't exist"""
        os.makedirs(self.vector_store_path, exist_ok=True)
        os.makedirs(self.cache_dir, exist_ok=True)
        os.makedirs(self.export_dir, exist_ok=True)


# Global settings instance
settings = Settings()

# Ensure directories exist on import
settings.ensure_directories()