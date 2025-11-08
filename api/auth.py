"""
API Authentication and Authorization
Implements API key-based authentication and rate limiting
"""

import os
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional
from fastapi import Header, HTTPException, status, Request
from fastapi.security import APIKeyHeader
import time

from src.core.cache import get_cache_client

# API Key header scheme
API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)

# Rate limiting configuration
RATE_LIMIT_PER_HOUR = int(os.getenv('RATE_LIMIT_PER_HOUR', '100'))
RATE_LIMIT_WINDOW = 3600  # 1 hour in seconds


class APIKeyManager:
    """Manage API keys and validation"""
    
    @staticmethod
    def generate_api_key() -> str:
        """
        Generate a new API key
        
        Returns:
            32-character API key
        """
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def hash_api_key(api_key: str) -> str:
        """
        Hash API key for secure storage
        
        Args:
            api_key: Plain API key
            
        Returns:
            SHA256 hash of API key
        """
        return hashlib.sha256(api_key.encode()).hexdigest()
    
    @staticmethod
    def validate_api_key(api_key: str) -> bool:
        """
        Validate API key
        
        For now, accepts any non-empty key for development.
        In production, validate against database.
        
        Args:
            api_key: API key to validate
            
        Returns:
            True if valid, False otherwise
        """
        # Development mode: accept master key or any key
        master_key = os.getenv('API_SECRET_KEY', 'dev-master-key-change-in-production')
        
        if api_key == master_key:
            return True
        
        # In production, check database for hashed key
        # For now, accept any non-empty key in development
        if os.getenv('ENVIRONMENT', 'development') == 'development':
            return bool(api_key and len(api_key) >= 8)
        
        return False


class RateLimiter:
    """Redis-based rate limiter"""
    
    def __init__(self):
        """Initialize rate limiter with Redis cache"""
        self.cache = get_cache_client()
    
    def check_rate_limit(self, identifier: str, limit: int = RATE_LIMIT_PER_HOUR) -> tuple[bool, dict]:
        """
        Check if request is within rate limit
        
        Args:
            identifier: Unique identifier (API key hash)
            limit: Maximum requests per hour
            
        Returns:
            Tuple of (allowed: bool, info: dict)
        """
        if not self.cache.is_connected():
            # If Redis unavailable, allow request but log warning
            return True, {
                "limit": limit,
                "remaining": limit,
                "reset": int(time.time() + RATE_LIMIT_WINDOW)
            }
        
        key = f"ratelimit:{identifier}"
        
        try:
            # Get current count
            current = self.cache.redis_client.get(key)
            current_count = int(current) if current else 0
            
            if current_count >= limit:
                # Rate limit exceeded
                ttl = self.cache.redis_client.ttl(key)
                reset_time = int(time.time() + ttl) if ttl > 0 else int(time.time() + RATE_LIMIT_WINDOW)
                
                return False, {
                    "limit": limit,
                    "remaining": 0,
                    "reset": reset_time
                }
            
            # Increment counter
            pipe = self.cache.redis_client.pipeline()
            pipe.incr(key)
            pipe.expire(key, RATE_LIMIT_WINDOW)
            pipe.execute()
            
            new_count = current_count + 1
            ttl = self.cache.redis_client.ttl(key)
            reset_time = int(time.time() + ttl) if ttl > 0 else int(time.time() + RATE_LIMIT_WINDOW)
            
            return True, {
                "limit": limit,
                "remaining": limit - new_count,
                "reset": reset_time
            }
            
        except Exception as e:
            print(f"Rate limit error: {e}")
            # On error, allow request
            return True, {
                "limit": limit,
                "remaining": limit,
                "reset": int(time.time() + RATE_LIMIT_WINDOW)
            }


# Global rate limiter instance
rate_limiter = RateLimiter()


async def verify_api_key(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
) -> str:
    """
    Verify API key from request header
    
    Args:
        x_api_key: API key from X-API-Key header
        
    Returns:
        API key if valid
        
    Raises:
        HTTPException: If API key is missing or invalid
    """
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key. Include X-API-Key header.",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    
    if not APIKeyManager.validate_api_key(x_api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    
    return x_api_key


async def check_rate_limit(
    request: Request,
    api_key: str = Header(..., alias="X-API-Key")
) -> dict:
    """
    Check rate limit for API key
    
    Args:
        request: FastAPI request object
        api_key: API key from header
        
    Returns:
        Rate limit info dict
        
    Raises:
        HTTPException: If rate limit exceeded
    """
    # Hash API key for identifier
    key_hash = APIKeyManager.hash_api_key(api_key)
    
    # Check rate limit
    allowed, limit_info = rate_limiter.check_rate_limit(key_hash)
    
    # Add rate limit headers to response
    request.state.rate_limit_headers = {
        "X-RateLimit-Limit": str(limit_info["limit"]),
        "X-RateLimit-Remaining": str(limit_info["remaining"]),
        "X-RateLimit-Reset": str(limit_info["reset"])
    }
    
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Try again after {limit_info['reset']}",
            headers=request.state.rate_limit_headers
        )
    
    return limit_info


def setup_auth_middleware(app):
    """
    Setup authentication middleware
    
    Args:
        app: FastAPI application instance
    """
    @app.middleware("http")
    async def add_rate_limit_headers(request: Request, call_next):
        """Add rate limit headers to response"""
        response = await call_next(request)
        
        # Add rate limit headers if available
        if hasattr(request.state, 'rate_limit_headers'):
            for header, value in request.state.rate_limit_headers.items():
                response.headers[header] = value
        
        return response
    
    return app


# Convenience function to get API key dependency
def get_api_key() -> callable:
    """Get API key dependency for route protection"""
    return verify_api_key


# Generate new API key (utility function)
def generate_new_api_key() -> dict:
    """
    Generate a new API key
    
    Returns:
        Dict with api_key and hashed_key
    """
    api_key = APIKeyManager.generate_api_key()
    hashed = APIKeyManager.hash_api_key(api_key)
    
    return {
        "api_key": api_key,
        "hashed_key": hashed,
        "created_at": datetime.now().isoformat()
    }


if __name__ == "__main__":
    # Example usage
    print("Generating new API key...")
    key_data = generate_new_api_key()
    print(f"API Key: {key_data['api_key']}")
    print(f"Hashed: {key_data['hashed_key']}")
    print(f"Created: {key_data['created_at']}")
    
    # Validate
    is_valid = APIKeyManager.validate_api_key(key_data['api_key'])
    print(f"Valid: {is_valid}")
