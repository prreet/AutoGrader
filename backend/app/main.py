"""
Main FastAPI Application
Entry point for the AI Autograding System backend
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
from contextlib import asynccontextmanager

from app.config import settings
from app.api.routes import auth, grading, references, export

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    logger.info("=== AI Autograding System Starting ===")
    logger.info(f"Environment: {settings.app_env}")
    logger.info(f"Vector Store: {settings.vector_store_path}")
    
    # Ensure directories
    settings.ensure_directories()
    
    yield
    
    # Shutdown
    logger.info("=== AI Autograding System Shutting Down ===")


# Create FastAPI app
app = FastAPI(
    title="AI Autograding System",
    description="Production-ready autograding system using OCR + RAG + LLM",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(grading.router)
app.include_router(references.router)
app.include_router(export.router)


# ==================== Root Endpoints ====================

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "AI Autograding System",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "environment": settings.app_env
    }


@app.get("/info")
async def info():
    """System information"""
    from app.services.rag.vector_store import vector_store
    from app.services.grading.groq_grader import groq_grader
    
    return {
        "system": {
            "environment": settings.app_env,
            "embedding_model": settings.embedding_model,
            "llm_model": settings.grading_model,
            "llm_temperature": settings.llm_temperature
        },
        "vector_store": vector_store.get_stats(),
        "grader": groq_grader.get_stats()
    }


# ==================== Error Handlers ====================

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return {
        "detail": "Internal server error",
        "message": str(exc) if settings.app_env == "development" else "An error occurred"
    }


# ==================== Main Entry Point ====================

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=(settings.app_env == "development"),
        log_level="info"
    )
