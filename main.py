"""
Main FastAPI application entry point.
This file initializes the FastAPI app and registers all agent routers.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from agents.scraper_agent.router import router as scraper_router
from middleware import RequestLoggingMiddleware, ErrorLoggingMiddleware
from logging_config import setup_logging, get_logger
from config import settings
import uvicorn

# Initialize logging
setup_logging(log_level=settings.LOG_LEVEL, json_logs=settings.JSON_LOGS)
logger = get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Multi-Agent Backend Service",
    description="Backend service with multiple specialized agents",
    version="1.0.0"
)

logger.info("Initializing Multi-Agent Backend Service")

# Add custom middleware
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(ErrorLoggingMiddleware)

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger.info("Middleware configured successfully")

# Register agent routers
app.include_router(scraper_router, prefix="/api", tags=["Scraper Agent"])
logger.info("Agent routers registered successfully")

@app.get("/")
async def root():
    """Root endpoint with service information."""
    logger.debug("Root endpoint accessed")
    return {
        "service": "Multi-Agent Backend Service",
        "version": "1.0.0",
        "agents": [
            {
                "name": "scraper_agent",
                "endpoint": "/api/scraper_agent",
                "description": "Extracts unique PDF links using a standard-library scraper"
            }
        ]
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    logger.debug("Health check endpoint accessed")
    return {"status": "healthy"}

if __name__ == "__main__":
    logger.info(f"Starting server on {settings.HOST}:{settings.PORT}")
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
        log_config=None  # Disable uvicorn's default logging config
    )
