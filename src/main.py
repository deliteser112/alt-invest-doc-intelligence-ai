"""Main FastAPI application for Alternative Investments Document Intelligence."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn

from .config import settings
from .api.routes import router
from .services.weaviate_service import weaviate_service
from .services.database_service import database_service
from .services.monitoring_service import monitoring_service

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Alternative Investments Document Intelligence Platform")
    
    try:
        # Initialize database
        await database_service.connect()
        logger.info("Database connected")
        
        # Initialize Weaviate collection
        weaviate_service.create_collection_if_not_exists()
        logger.info("Weaviate collection initialized")
        
        # Initialize monitoring
        monitoring_service.update_health_status("database", "healthy")
        monitoring_service.update_health_status("weaviate", "healthy")
        monitoring_service.update_health_status("api", "healthy")
        
    except Exception as e:
        logger.error(f"Failed to initialize services: {e}")
        monitoring_service.update_health_status("api", "unhealthy", str(e))
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down application")
    await database_service.disconnect()
    weaviate_service.close()
    monitoring_service.update_health_status("api", "unhealthy", "Shutting down")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-native platform for alternative investment document intelligence",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api/v1")

# Serve static files (for frontend)
app.mount("/static", StaticFiles(directory="frontend/build"), name="static")

# Serve frontend
@app.get("/")
async def serve_frontend():
    """Serve the React frontend."""
    return FileResponse("frontend/build/index.html")


@app.get("/api/v1/")
async def root():
    """Root endpoint."""
    return {
        "message": "Alternative Investments Document Intelligence API",
        "version": settings.app_version,
        "docs": "/docs"
    }


if __name__ == "__main__":
    uvicorn.run(
        "src.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
