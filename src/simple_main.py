"""Simplified main application for Alternative Investments Document Intelligence Platform."""

import logging
import os
import tracemalloc
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn

from .api.simple_routes import router

# Enable tracemalloc for better debugging
tracemalloc.start()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

# Create FastAPI application
app = FastAPI(
    title="Alternative Investments Document Intelligence Platform",
    description="""
    ## AI-Powered Document Processing Platform
    
    This platform provides comprehensive document intelligence capabilities for alternative investment documents including:
    
    * **Document Classification**: AI-powered classification of Capital Calls, Distributions, Valuations, and Quarterly Updates
    * **Field Extraction**: Automated extraction of structured data from financial documents
    * **Vector Search**: Semantic search capabilities using Weaviate vector database
    * **AI Insights**: Generate intelligent insights from document collections
    * **Real-time Processing**: Live document processing with status updates
    
    ### Key Features
    - Upload and process PDF documents
    - AI-powered document type classification
    - Structured field extraction with confidence scores
    - Semantic search across document collections
    - Generate AI-powered insights and analytics
    - Real-time processing status monitoring
    
    ### Supported Document Types
    - **Capital Call Notices**: Fund ID, Call Date, LP ID, Call Amount, Currency, Call Number
    - **Distribution Notices**: Fund ID, Distribution Date, LP ID, Distribution Amount, Type (ROC, CI)
    - **Valuation Reports**: Valuation Date, Methodology, Inputs, Final Valuation
    - **Quarterly Updates**: KPIs and narrative highlights
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    contact={
        "name": "Alternative Investments Document Intelligence",
        "url": "http://localhost:8001",
        "email": "support@altinvest-docintel.com",
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT",
    },
    servers=[
        {
            "url": "http://localhost:8001",
            "description": "Development server"
        },
        {
            "url": "https://api.altinvest-docintel.com",
            "description": "Production server"
        }
    ]
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router)

# Serve static files (if frontend is built)
if os.path.exists("frontend/build"):
    app.mount("/static", StaticFiles(directory="frontend/build/static"), name="static")
    
    @app.get("/")
    async def serve_frontend():
        return FileResponse("frontend/build/index.html")
else:
    @app.get("/")
    async def root():
        return {
            "message": "Alternative Investments Document Intelligence Platform",
            "version": "1.0.0",
            "docs": "/docs",
            "api": "/api/v1"
        }

# Health check endpoint
@app.get("/health")
async def health():
    """Simple health check."""
    return {"status": "healthy", "message": "Service is running"}

if __name__ == "__main__":
    # Set environment variables
    os.environ["PYTHONPATH"] = os.getcwd()
    
    # Start the application
    uvicorn.run(
        "src.simple_main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )
