"""
Redis Cache Module for Deep Research AI Agent

Provides caching for search results and analysis to:
- Reduce API costs (Tavily + Gemini)
- Improve response times
- Enable offline operation for cached queries

Cache Structure:
- search:{query_hash}:{iteration} -> JSON (1 hour TTL)
- analysis:{query_hash}:{iteration} -> JSON (24 hour TTL)
- stats:cache_hits -> Counter
- stats:cache_misses -> Counter
"""

import hashlib
import json
import logging
from typing import Any, Dict, List, Optional
from datetime import timedelta

try:
    import redis
    from redis import Redis, ConnectionError as RedisConnectionError
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    Redis = None
    RedisConnectionError = Exception

logger = logging.getLogger(__name__)


class CacheClient:
    """Redis cache client with graceful degradation"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379/0", enabled: bool = True):
        """
        Initialize Redis cache client
        
        Args:
            redis_url: Redis connection URL
            enabled: Whether caching is enabled
        """
        self.enabled = enabled and REDIS_AVAILABLE
        self.redis_client: Optional[Redis] = None
        self._connected = False
        
        if not REDIS_AVAILABLE:
            logger.warning("Redis not available - caching disabled. Install: pip install redis hiredis")
            self.enabled = False
            return
        
        if self.enabled:
            try:
                self.redis_client = redis.from_url(
                    redis_url,
                    decode_responses=True,
                    socket_connect_timeout=2,
                    socket_timeout=2
                )
                # Test connection
                self.redis_client.ping()
                self._connected = True
                logger.info(f"✅ Redis cache connected: {redis_url}")
            except Exception as e:
                logger.warning(f"❌ Redis connection failed: {e}. Caching disabled.")
                self.enabled = False
                self._connected = False
    
    def is_connected(self) -> bool:
        """Check if Redis is connected"""
        if not self.enabled or not self.redis_client:
            return False
        
        try:
            self.redis_client.ping()
            return True
        except:
            return False
    
    @staticmethod
    def generate_cache_key(query: str, iteration: int, prefix: str = "search") -> str:
        """
        Generate cache key from query and iteration
        
        Args:
            query: Research query
            iteration: Iteration number
            prefix: Key prefix (search, analysis)
            
        Returns:
            Cache key string
        """
        # Create deterministic hash of query
        query_hash = hashlib.sha256(query.lower().strip().encode()).hexdigest()[:16]
        return f"{prefix}:{query_hash}:{iteration}"
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found
        """
        if not self.enabled or not self.redis_client:
            return None
        
        try:
            value = self.redis_client.get(key)
            if value:
                self._increment_stat("cache_hits")
                logger.debug(f"✅ Cache HIT: {key}")
                return json.loads(value)
            else:
                self._increment_stat("cache_misses")
                logger.debug(f"❌ Cache MISS: {key}")
                return None
        except Exception as e:
            logger.error(f"Cache GET error for {key}: {e}")
            return None
    
    def set(
        self, 
        key: str, 
        value: Any, 
        ttl_seconds: int = 3600
    ) -> bool:
        """
        Set value in cache with TTL
        
        Args:
            key: Cache key
            value: Value to cache (will be JSON serialized)
            ttl_seconds: Time to live in seconds (default: 1 hour)
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled or not self.redis_client:
            return False
        
        try:
            json_value = json.dumps(value, default=str)
            self.redis_client.setex(
                key,
                timedelta(seconds=ttl_seconds),
                json_value
            )
            logger.debug(f"💾 Cache SET: {key} (TTL: {ttl_seconds}s)")
            return True
        except Exception as e:
            logger.error(f"Cache SET error for {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """
        Delete key from cache
        
        Args:
            key: Cache key
            
        Returns:
            True if deleted, False otherwise
        """
        if not self.enabled or not self.redis_client:
            return False
        
        try:
            result = self.redis_client.delete(key)
            logger.debug(f"🗑️ Cache DELETE: {key}")
            return result > 0
        except Exception as e:
            logger.error(f"Cache DELETE error for {key}: {e}")
            return False
    
    def clear_pattern(self, pattern: str) -> int:
        """
        Clear all keys matching pattern
        
        Args:
            pattern: Key pattern (e.g., "search:*")
            
        Returns:
            Number of keys deleted
        """
        if not self.enabled or not self.redis_client:
            return 0
        
        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                deleted = self.redis_client.delete(*keys)
                logger.info(f"🗑️ Cleared {deleted} keys matching '{pattern}'")
                return deleted
            return 0
        except Exception as e:
            logger.error(f"Cache CLEAR error for pattern {pattern}: {e}")
            return 0
    
    def _increment_stat(self, stat_name: str) -> None:
        """Increment cache statistics counter"""
        if not self.enabled or not self.redis_client:
            return
        
        try:
            self.redis_client.incr(f"stats:{stat_name}")
        except:
            pass  # Ignore stats errors
    
    def get_stats(self) -> Dict[str, int]:
        """
        Get cache statistics
        
        Returns:
            Dictionary with cache statistics
        """
        if not self.enabled or not self.redis_client:
            return {
                "enabled": False,
                "connected": False,
                "cache_hits": 0,
                "cache_misses": 0,
                "hit_rate": 0.0
            }
        
        try:
            hits = int(self.redis_client.get("stats:cache_hits") or 0)
            misses = int(self.redis_client.get("stats:cache_misses") or 0)
            total = hits + misses
            hit_rate = (hits / total * 100) if total > 0 else 0.0
            
            return {
                "enabled": True,
                "connected": self.is_connected(),
                "cache_hits": hits,
                "cache_misses": misses,
                "total_requests": total,
                "hit_rate": round(hit_rate, 2)
            }
        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            return {
                "enabled": True,
                "connected": False,
                "cache_hits": 0,
                "cache_misses": 0,
                "hit_rate": 0.0
            }
    
    def clear_stats(self) -> None:
        """Reset cache statistics"""
        if not self.enabled or not self.redis_client:
            return
        
        try:
            self.redis_client.delete("stats:cache_hits", "stats:cache_misses")
            logger.info("📊 Cache stats cleared")
        except Exception as e:
            logger.error(f"Error clearing cache stats: {e}")
    
    def cache_search_results(
        self, 
        query: str, 
        iteration: int, 
        results: List[Dict[str, Any]]
    ) -> bool:
        """
        Cache search results
        
        Args:
            query: Research query
            iteration: Iteration number
            results: Search results to cache
            
        Returns:
            True if cached successfully
        """
        key = self.generate_cache_key(query, iteration, "search")
        return self.set(key, results, ttl_seconds=3600)  # 1 hour
    
    def get_cached_search_results(
        self, 
        query: str, 
        iteration: int
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Get cached search results
        
        Args:
            query: Research query
            iteration: Iteration number
            
        Returns:
            Cached search results or None
        """
        key = self.generate_cache_key(query, iteration, "search")
        return self.get(key)
    
    def cache_analysis(
        self, 
        query: str, 
        iteration: int, 
        analysis: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Cache analysis result
        
        Args:
            query: Research query
            iteration: Iteration number
            analysis: Analysis text
            metadata: Optional metadata
            
        Returns:
            True if cached successfully
        """
        key = self.generate_cache_key(query, iteration, "analysis")
        data = {
            "analysis": analysis,
            "metadata": metadata or {},
            "iteration": iteration
        }
        return self.set(key, data, ttl_seconds=86400)  # 24 hours
    
    def get_cached_analysis(
        self, 
        query: str, 
        iteration: int
    ) -> Optional[Dict[str, Any]]:
        """
        Get cached analysis
        
        Args:
            query: Research query
            iteration: Iteration number
            
        Returns:
            Cached analysis data or None
        """
        key = self.generate_cache_key(query, iteration, "analysis")
        return self.get(key)


# Global cache instance
_cache_client: Optional[CacheClient] = None


def get_cache_client(redis_url: str = "redis://localhost:6379/0") -> CacheClient:
    """
    Get or create global cache client
    
    Args:
        redis_url: Redis connection URL
        
    Returns:
        CacheClient instance
    """
    global _cache_client
    
    if _cache_client is None:
        _cache_client = CacheClient(redis_url=redis_url)
    
    return _cache_client


def reset_cache_client() -> None:
    """Reset global cache client (for testing)"""
    global _cache_client
    _cache_client = None


# Convenience functions
def cache_search_results(query: str, iteration: int, results: List[Dict[str, Any]]) -> bool:
    """Cache search results (convenience function)"""
    return get_cache_client().cache_search_results(query, iteration, results)


def get_cached_search_results(query: str, iteration: int) -> Optional[List[Dict[str, Any]]]:
    """Get cached search results (convenience function)"""
    return get_cache_client().get_cached_search_results(query, iteration)


def cache_analysis(query: str, iteration: int, analysis: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
    """Cache analysis (convenience function)"""
    return get_cache_client().cache_analysis(query, iteration, analysis, metadata)


def get_cached_analysis(query: str, iteration: int) -> Optional[Dict[str, Any]]:
    """Get cached analysis (convenience function)"""
    return get_cache_client().get_cached_analysis(query, iteration)


def get_cache_stats() -> Dict[str, int]:
    """Get cache statistics (convenience function)"""
    return get_cache_client().get_stats()


if __name__ == "__main__":
    # Example usage and testing
    logging.basicConfig(level=logging.DEBUG)
    
    # Create cache client
    cache = CacheClient()
    
    if cache.is_connected():
        print("✅ Redis connected!")
        
        # Test search caching
        test_query = "What is quantum computing?"
        test_results = [
            {"url": "https://example.com", "content": "Test content"}
        ]
        
        cache.cache_search_results(test_query, 1, test_results)
        cached = cache.get_cached_search_results(test_query, 1)
        print(f"Cached search results: {cached}")
        
        # Test analysis caching
        test_analysis = "This is a test analysis."
        cache.cache_analysis(test_query, 1, test_analysis)
        cached_analysis = cache.get_cached_analysis(test_query, 1)
        print(f"Cached analysis: {cached_analysis}")
        
        # Get stats
        stats = cache.get_stats()
        print(f"Cache stats: {stats}")
    else:
        print("❌ Redis not connected - caching disabled")
