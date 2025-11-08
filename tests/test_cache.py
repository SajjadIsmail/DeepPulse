"""
Phase 8 Cache Tests
Tests for Redis caching functionality
"""

import pytest
import time
from datetime import datetime
from src.cache import (
    CacheClient,
    get_cache_client,
    generate_cache_key,
    cache_search_results,
    get_cached_search_results,
    cache_analysis,
    get_cached_analysis
)


class TestCacheKeyGeneration:
    """Test cache key generation"""
    
    def test_generate_cache_key_basic(self):
        """Test basic key generation"""
        key1 = generate_cache_key("test query", 1)
        key2 = generate_cache_key("test query", 1)
        
        # Same inputs should generate same key
        assert key1 == key2
        assert key1.startswith("cache:")
    
    def test_generate_cache_key_different_queries(self):
        """Test different queries generate different keys"""
        key1 = generate_cache_key("query 1", 1)
        key2 = generate_cache_key("query 2", 1)
        
        assert key1 != key2
    
    def test_generate_cache_key_different_iterations(self):
        """Test different iterations generate different keys"""
        key1 = generate_cache_key("test query", 1)
        key2 = generate_cache_key("test query", 2)
        
        assert key1 != key2
    
    def test_generate_cache_key_case_sensitive(self):
        """Test case sensitivity"""
        key1 = generate_cache_key("Test Query", 1)
        key2 = generate_cache_key("test query", 1)
        
        # Should be different (case matters)
        assert key1 != key2


class TestCacheClient:
    """Test CacheClient class"""
    
    @pytest.fixture
    def cache_client(self):
        """Create cache client for testing"""
        # Try to connect to Redis, gracefully handle if not available
        client = get_cache_client()
        if client.is_connected():
            # Clear test keys before each test
            client.clear_pattern("test:*")
        return client
    
    def test_cache_client_initialization(self, cache_client):
        """Test cache client can be initialized"""
        assert cache_client is not None
        # Connection status doesn't matter (graceful degradation)
    
    def test_set_and_get(self, cache_client):
        """Test basic set and get operations"""
        if not cache_client.is_connected():
            pytest.skip("Redis not available")
        
        key = "test:basic"
        value = {"data": "test value", "number": 42}
        
        # Set value
        result = cache_client.set(key, value)
        assert result is True
        
        # Get value
        retrieved = cache_client.get(key)
        assert retrieved == value
    
    def test_get_nonexistent_key(self, cache_client):
        """Test getting non-existent key returns None"""
        if not cache_client.is_connected():
            pytest.skip("Redis not available")
        
        result = cache_client.get("test:nonexistent")
        assert result is None
    
    def test_delete(self, cache_client):
        """Test delete operation"""
        if not cache_client.is_connected():
            pytest.skip("Redis not available")
        
        key = "test:delete"
        cache_client.set(key, {"data": "test"})
        
        # Verify it exists
        assert cache_client.get(key) is not None
        
        # Delete it
        result = cache_client.delete(key)
        assert result is True
        
        # Verify it's gone
        assert cache_client.get(key) is None
    
    def test_expiration(self, cache_client):
        """Test TTL/expiration"""
        if not cache_client.is_connected():
            pytest.skip("Redis not available")
        
        key = "test:expiration"
        value = {"data": "expires soon"}
        
        # Set with 2 second TTL
        cache_client.set(key, value, ttl=2)
        
        # Should exist immediately
        assert cache_client.get(key) == value
        
        # Wait for expiration
        time.sleep(3)
        
        # Should be gone
        assert cache_client.get(key) is None
    
    def test_clear_pattern(self, cache_client):
        """Test clearing keys by pattern"""
        if not cache_client.is_connected():
            pytest.skip("Redis not available")
        
        # Set multiple keys
        cache_client.set("test:pattern:1", {"id": 1})
        cache_client.set("test:pattern:2", {"id": 2})
        cache_client.set("test:other", {"id": 3})
        
        # Clear pattern
        count = cache_client.clear_pattern("test:pattern:*")
        assert count == 2
        
        # Verify pattern keys are gone
        assert cache_client.get("test:pattern:1") is None
        assert cache_client.get("test:pattern:2") is None
        
        # Verify other key still exists
        assert cache_client.get("test:other") is not None
    
    def test_statistics(self, cache_client):
        """Test cache statistics tracking"""
        if not cache_client.is_connected():
            pytest.skip("Redis not available")
        
        # Reset stats
        cache_client.clear_stats()
        
        # Perform operations
        cache_client.set("test:stats", {"data": "test"})
        cache_client.get("test:stats")  # Hit
        cache_client.get("test:nonexistent")  # Miss
        
        # Check stats
        stats = cache_client.get_stats()
        assert stats["hits"] >= 1
        assert stats["misses"] >= 1
        assert stats["connected"] is True


class TestSearchCaching:
    """Test search result caching functions"""
    
    @pytest.fixture
    def cache_client(self):
        """Create cache client"""
        client = get_cache_client()
        if client.is_connected():
            client.clear_pattern("search:*")
        return client
    
    def test_cache_and_retrieve_search_results(self, cache_client):
        """Test caching and retrieving search results"""
        if not cache_client.is_connected():
            pytest.skip("Redis not available")
        
        query = "test search query"
        iteration = 1
        results = [
            {"title": "Result 1", "url": "https://example.com/1", "content": "Content 1"},
            {"title": "Result 2", "url": "https://example.com/2", "content": "Content 2"}
        ]
        
        # Cache results
        success = cache_search_results(query, iteration, results)
        assert success is True
        
        # Retrieve results
        cached = get_cached_search_results(query, iteration)
        assert cached is not None
        assert len(cached) == 2
        assert cached[0]["title"] == "Result 1"
        assert cached[1]["url"] == "https://example.com/2"
    
    def test_cache_miss_search(self, cache_client):
        """Test cache miss for search"""
        if not cache_client.is_connected():
            pytest.skip("Redis not available")
        
        result = get_cached_search_results("nonexistent query", 1)
        assert result is None


class TestAnalysisCaching:
    """Test analysis result caching functions"""
    
    @pytest.fixture
    def cache_client(self):
        """Create cache client"""
        client = get_cache_client()
        if client.is_connected():
            client.clear_pattern("analysis:*")
        return client
    
    def test_cache_and_retrieve_analysis(self, cache_client):
        """Test caching and retrieving analysis"""
        if not cache_client.is_connected():
            pytest.skip("Redis not available")
        
        query = "test analysis query"
        iteration = 1
        analysis = "This is a detailed analysis of the research topic."
        sources = [
            {"title": "Source 1", "url": "https://example.com/1"},
            {"title": "Source 2", "url": "https://example.com/2"}
        ]
        
        # Cache analysis
        success = cache_analysis(query, iteration, analysis, sources)
        assert success is True
        
        # Retrieve analysis
        cached = get_cached_analysis(query, iteration)
        assert cached is not None
        assert cached["analysis"] == analysis
        assert len(cached["sources"]) == 2
        assert "timestamp" in cached
        assert cached["iteration"] == iteration
    
    def test_cache_miss_analysis(self, cache_client):
        """Test cache miss for analysis"""
        if not cache_client.is_connected():
            pytest.skip("Redis not available")
        
        result = get_cached_analysis("nonexistent query", 1)
        assert result is None


class TestCacheIntegration:
    """Integration tests for caching"""
    
    @pytest.fixture
    def cache_client(self):
        """Create cache client"""
        client = get_cache_client()
        if client.is_connected():
            client.clear_pattern("search:*")
            client.clear_pattern("analysis:*")
            client.clear_stats()
        return client
    
    def test_full_research_caching(self, cache_client):
        """Test complete research workflow with caching"""
        if not cache_client.is_connected():
            pytest.skip("Redis not available")
        
        query = "AI agent architectures"
        
        # Iteration 1
        search_results_1 = [
            {"title": "AI Agents", "url": "https://example.com/ai", "content": "About AI"}
        ]
        analysis_1 = "Initial analysis of AI agents"
        
        cache_search_results(query, 1, search_results_1)
        cache_analysis(query, 1, analysis_1, search_results_1)
        
        # Iteration 2
        search_results_2 = [
            {"title": "More AI", "url": "https://example.com/more", "content": "More info"}
        ]
        analysis_2 = "Deeper analysis"
        
        cache_search_results(query, 2, search_results_2)
        cache_analysis(query, 2, analysis_2, search_results_2)
        
        # Verify all cached
        assert get_cached_search_results(query, 1) is not None
        assert get_cached_search_results(query, 2) is not None
        assert get_cached_analysis(query, 1) is not None
        assert get_cached_analysis(query, 2) is not None
        
        # Check stats
        stats = cache_client.get_stats()
        assert stats["hits"] >= 4  # 4 successful retrievals
    
    def test_cache_graceful_degradation(self):
        """Test cache works without Redis"""
        # Create client with invalid URL
        client = CacheClient(redis_url="redis://invalid:9999")
        
        # Should not be connected
        assert not client.is_connected()
        
        # Operations should not fail
        assert client.set("test", {"data": "test"}) is False
        assert client.get("test") is None
        assert client.get_stats()["connected"] is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
