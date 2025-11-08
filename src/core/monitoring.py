"""
Health check and monitoring module for production deployment.
Provides endpoints and utilities for monitoring application health.
"""

import logging
import time
from datetime import datetime
from typing import Dict, Any
import psutil
import os

logger = logging.getLogger(__name__)


class HealthChecker:
    """Health check and monitoring utility."""
    
    def __init__(self):
        """Initialize health checker."""
        self.start_time = datetime.now()
        self.request_count = 0
        self.error_count = 0
    
    def check_health(self) -> Dict[str, Any]:
        """
        Perform comprehensive health check.
        
        Returns:
            Dict with health status and metrics
        """
        status = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "uptime_seconds": (datetime.now() - self.start_time).total_seconds(),
            "checks": {}
        }
        
        # Check system resources
        try:
            status["checks"]["system"] = self._check_system()
        except Exception as e:
            logger.error(f"System check failed: {e}")
            status["checks"]["system"] = {"status": "error", "error": str(e)}
            status["status"] = "unhealthy"
        
        # Check environment variables
        try:
            status["checks"]["environment"] = self._check_environment()
        except Exception as e:
            logger.error(f"Environment check failed: {e}")
            status["checks"]["environment"] = {"status": "error", "error": str(e)}
            status["status"] = "degraded"
        
        # Check database
        try:
            status["checks"]["database"] = self._check_database()
        except Exception as e:
            logger.error(f"Database check failed: {e}")
            status["checks"]["database"] = {"status": "error", "error": str(e)}
            status["status"] = "degraded"
        
        return status
    
    def _check_system(self) -> Dict[str, Any]:
        """Check system resources."""
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        checks = {
            "status": "healthy",
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent,
            "memory_available_mb": memory.available / (1024 * 1024),
            "disk_percent": disk.percent,
            "disk_free_gb": disk.free / (1024 * 1024 * 1024)
        }
        
        # Set warning thresholds
        if cpu_percent > 80:
            checks["status"] = "warning"
            checks["warnings"] = checks.get("warnings", []) + ["High CPU usage"]
        
        if memory.percent > 85:
            checks["status"] = "warning"
            checks["warnings"] = checks.get("warnings", []) + ["High memory usage"]
        
        if disk.percent > 90:
            checks["status"] = "warning"
            checks["warnings"] = checks.get("warnings", []) + ["Low disk space"]
        
        return checks
    
    def _check_environment(self) -> Dict[str, Any]:
        """Check required environment variables."""
        required_vars = ["GOOGLE_API_KEY", "TAVILY_API_KEY"]
        missing_vars = []
        
        for var in required_vars:
            if not os.getenv(var):
                missing_vars.append(var)
        
        if missing_vars:
            return {
                "status": "error",
                "missing_variables": missing_vars
            }
        
        return {
            "status": "healthy",
            "configured_variables": len(required_vars)
        }
    
    def _check_database(self) -> Dict[str, Any]:
        """Check database connectivity."""
        try:
            from src.core.database import get_db
            
            db = get_db()
            stats = db.get_statistics()
            
            return {
                "status": "healthy",
                "total_queries": stats.get('total_queries', 0),
                "database_path": db.db_path
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def get_metrics(self) -> Dict[str, Any]:
        """
        Get application metrics.
        
        Returns:
            Dict with application metrics
        """
        uptime = (datetime.now() - self.start_time).total_seconds()
        
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "uptime_seconds": uptime,
            "uptime_formatted": self._format_uptime(uptime),
            "requests": {
                "total": self.request_count,
                "errors": self.error_count,
                "success": self.request_count - self.error_count,
                "error_rate": (self.error_count / self.request_count * 100) if self.request_count > 0 else 0
            },
            "system": {
                "cpu_percent": psutil.cpu_percent(interval=0.1),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_percent": psutil.disk_usage('/').percent
            }
        }
        
        return metrics
    
    def _format_uptime(self, seconds: float) -> str:
        """Format uptime in human-readable format."""
        days = int(seconds // 86400)
        hours = int((seconds % 86400) // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        parts = []
        if days > 0:
            parts.append(f"{days}d")
        if hours > 0:
            parts.append(f"{hours}h")
        if minutes > 0:
            parts.append(f"{minutes}m")
        parts.append(f"{secs}s")
        
        return " ".join(parts)
    
    def increment_request(self):
        """Increment request counter."""
        self.request_count += 1
    
    def increment_error(self):
        """Increment error counter."""
        self.error_count += 1
    
    def is_ready(self) -> bool:
        """
        Check if application is ready to serve requests.
        
        Returns:
            bool: True if ready, False otherwise
        """
        health = self.check_health()
        return health["status"] in ["healthy", "degraded"]


# Global instance
_health_checker = None


def get_health_checker() -> HealthChecker:
    """Get or create global health checker instance."""
    global _health_checker
    if _health_checker is None:
        _health_checker = HealthChecker()
    return _health_checker
