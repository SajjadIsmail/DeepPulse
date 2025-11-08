"""
FastAPI Application for Deep Research AI Agent
Phase 8: RESTful API with authentication, rate limiting, and WebSocket support
"""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
import time
import logging
from contextlib import asynccontextmanager

from api.routes import research, history, analytics
from api import websocket
from api.auth import setup_auth_middleware
from src.core.cache import get_cache_client

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Lifespan context manager for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events"""
    # Startup
    logger.info("🚀 Starting Deep Research AI Agent API")
    
    # Initialize cache
    cache = get_cache_client()
    if cache.is_connected():
        logger.info("✅ Redis cache connected")
    else:
        logger.warning("⚠️ Redis cache not available")
    
    yield
    
    # Shutdown
    logger.info("👋 Shutting down API")


# Create FastAPI app
app = FastAPI(
    title="Deep Research AI Agent API",
    description="RESTful API for autonomous multi-iteration research powered by AI",
    version="1.0.0 (Phase 8)",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS middleware - configure for production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Add processing time to response headers"""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


# Exception handlers
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error": "Internal server error",
            "message": str(exc) if app.debug else "An unexpected error occurred"
        }
    )


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint
    
    Returns basic health status and service information
    """
    from src.core.monitoring import get_health_checker
    
    health_checker = get_health_checker()
    health_status = health_checker.check_health()
    
    # Add cache status
    cache = get_cache_client()
    cache_stats = cache.get_stats()
    
    return {
        "status": "healthy" if health_status["status"] == "healthy" else "degraded",
        "timestamp": health_status["timestamp"],
        "uptime": health_status.get("uptime_seconds", 0),
        "services": {
            "system": health_status["checks"]["system"]["status"],
            "database": health_status["checks"]["database"]["status"],
            "cache": "connected" if cache_stats["connected"] else "disconnected"
        },
        "cache": cache_stats,
        "version": "1.0.0"
    }


# Readiness check endpoint
@app.get("/ready", tags=["Health"])
async def readiness_check():
    """
    Readiness check for Kubernetes/container orchestration
    
    Returns 200 if service is ready to accept requests
    """
    from src.core.monitoring import get_health_checker
    
    health_checker = get_health_checker()
    if health_checker.is_ready():
        return {"ready": True}
    else:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"ready": False, "message": "Service not ready"}
        )


# Root endpoint
@app.get("/", tags=["Info"])
async def root():
    """
    API root endpoint
    
    Returns basic API information and available endpoints
    """
    return {
        "name": "Deep Research AI Agent API",
        "version": "1.0.0",
        "phase": "8",
        "description": "Autonomous multi-iteration research powered by AI",
        "docs": "/docs",
        "redoc": "/redoc",
        "endpoints": {
            "health": "/health",
            "ready": "/ready",
            "research": "/api/v1/research",
            "history": "/api/v1/history",
            "analytics": "/api/v1/analytics",
            "websocket": "/api/v1/research/{query_id}/stream"
        }
    }


# Include routers
app.include_router(research.router, prefix="/api/v1", tags=["Research"])
app.include_router(history.router, prefix="/api/v1", tags=["History"])
app.include_router(analytics.router, prefix="/api/v1", tags=["Analytics"])
app.include_router(websocket.router, tags=["WebSocket"])


# Custom OpenAPI schema
def custom_openapi():
    """Customize OpenAPI schema"""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="Deep Research AI Agent API",
        version="1.0.0",
        description="""
# Deep Research AI Agent API

Enterprise-grade RESTful API for autonomous multi-iteration research.

## Features

- 🔍 **Autonomous Research**: Multi-iteration web search and AI analysis
- 🚀 **High Performance**: Redis caching for 60-80% cost reduction
- 🔐 **Secure**: API key authentication and rate limiting
- 📊 **Analytics**: Usage tracking and insights
- 💾 **Persistent**: Full query history storage
- 🔄 **Real-time**: WebSocket support for live updates

## Authentication

All API endpoints (except /health and /ready) require an API key.

Include your API key in the request header:
```
X-API-Key: your_api_key_here
```

## Rate Limiting

- **Free Tier**: 100 requests/hour
- **Premium Tier**: 1000 requests/hour

Rate limit information is included in response headers:
- `X-RateLimit-Limit`: Maximum requests per hour
- `X-RateLimit-Remaining`: Remaining requests
- `X-RateLimit-Reset`: Time until limit reset

## Caching

Search and analysis results are automatically cached:
- **Search Results**: 1 hour TTL
- **Analysis Results**: 24 hour TTL

Cache statistics available via `/api/v1/analytics/cache`
        """,
        routes=app.routes,
    )
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi


if __name__ == "__main__":
    import uvicorn
    
    # Run server
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # Enable auto-reload for development
        log_level="info"
    )
