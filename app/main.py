from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager
import time

from app.core.config import settings
from app.core.logging import logger
from app.routers import auth, services as notes, study, health
from app.middleware.security import SecurityHeadersMiddleware
from app.middleware.rate_limit import general_limiter


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    logger.info("🚀 Application starting up...")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Frontend origin: {settings.FRONTEND_ORIGIN}")
    
    # Start cleanup task for rate limiter
    import asyncio
    cleanup_task = asyncio.create_task(general_limiter.cleanup_old_entries())
    
    yield
    
    # Cleanup on shutdown
    cleanup_task.cancel()
    logger.info("👋 Application shutting down...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Production-ready Email OTP Authentication API with JWT",
    docs_url="/api/docs" if settings.ENVIRONMENT == "development" else None,
    redoc_url="/api/redoc" if settings.ENVIRONMENT == "development" else None,
    lifespan=lifespan
)

# Security headers middleware
app.add_middleware(SecurityHeadersMiddleware)

# CORS configuration
allowed_origins = settings.FRONTEND_ORIGIN.split(",") if "," in settings.FRONTEND_ORIGIN else [settings.FRONTEND_ORIGIN]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    max_age=3600,
)

# Request logging middleware with request ID tracking
@app.middleware("http")
async def log_requests(request: Request, call_next):
    import uuid
    
    # Generate unique request ID
    request_id = str(uuid.uuid4())[:8]
    start_time = time.time()
    
    # Add request ID to request state for use in endpoints
    request.state.request_id = request_id
    
    logger.info(f"[{request_id}] {request.method} {request.url.path} - Client: {request.client.host if request.client else 'unknown'}")
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    
    # Add request ID to response headers for tracking
    response.headers["X-Request-ID"] = request_id
    
    # Log with performance warning if slow
    log_msg = f"[{request_id}] {request.method} {request.url.path} - Status: {response.status_code} - Duration: {process_time:.3f}s"
    if process_time > 5.0:
        logger.warning(f"SLOW REQUEST: {log_msg}")
    elif process_time > 2.0:
        logger.info(f"⚠️  {log_msg}")
    else:
        logger.info(log_msg)
    
    return response

# Global exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors with detailed messages."""
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(x) for x in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })
    
    logger.warning(f"Validation error on {request.url.path}: {errors}")
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Validation error", "errors": errors}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    logger.error(f"Unhandled exception on {request.url.path}: {str(exc)}", exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error. Please try again later."}
    )

# Health check endpoint
@app.get("/health", tags=["health"])
async def health_check():
    """Health check endpoint for load balancers and monitoring."""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT
    }

@app.get("/", tags=["root"])
async def root():
    """API root endpoint."""
    return {
        "message": "Email OTP Authentication API",
        "version": settings.APP_VERSION,
        "docs": "/api/docs" if settings.ENVIRONMENT == "development" else None
    }

# Routers
app.include_router(health.router, prefix="/api")
app.include_router(auth.router, prefix="/auth", tags=["Authentication"]) 
app.include_router(notes.router, prefix="/notes", tags=["Notes"])
app.include_router(study.router, prefix="/api", tags=["Study"])