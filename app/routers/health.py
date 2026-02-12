"""
Health check endpoints for monitoring.
"""
from fastapi import APIRouter, status
from datetime import datetime
from typing import Dict, Any
from ..core.logging import logger
from ..core.config import settings
from ..db.dynamo import get_dynamo_resource

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/", status_code=status.HTTP_200_OK)
def health_check() -> Dict[str, Any]:
    """
    Basic health check endpoint.
    
    Returns:
        Health status information
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "environment": settings.ENVIRONMENT,
        "version": settings.APP_VERSION
    }


@router.get("/ready", status_code=status.HTTP_200_OK)
def readiness_check() -> Dict[str, Any]:
    """
    Readiness check - verifies all dependencies are available.
    
    Returns:
        Readiness status with dependency checks
    """
    checks = {
        "database": False,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    # Check DynamoDB connection
    try:
        dynamodb = get_dynamo_resource()
        # Try to list tables to verify connection
        list(dynamodb.tables.limit(1))
        checks["database"] = True
    except Exception as e:
        logger.error(f"Database readiness check failed: {str(e)}")
        checks["database"] = False
    
    all_ready = all(checks.values() for k, v in checks.items() if k != "timestamp")
    
    return {
        "status": "ready" if all_ready else "not_ready",
        "checks": checks
    }


@router.get("/live", status_code=status.HTTP_200_OK)
def liveness_check() -> Dict[str, Any]:
    """
    Liveness check - verifies the application is running.
    
    Returns:
        Liveness status
    """
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat()
    }
