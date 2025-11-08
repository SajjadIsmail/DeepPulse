"""
Phase 8 API Tests
Tests for FastAPI endpoints, authentication, and rate limiting
"""

import pytest
from fastapi.testclient import TestClient
import time
import os

# Set test environment
os.environ["API_SECRET_KEY"] = "test_master_key_12345"
os.environ["CACHE_ENABLED"] = "false"

from api.main import app
from api.auth import APIKeyManager, RateLimiter

client = TestClient(app)


class TestHealthEndpoints:
    """Test health check endpoints"""
    
    def test_root_endpoint(self):
        """Test root endpoint returns API info"""
        response = client.get("/")
        assert response.status_code == 200
        
        data = response.json()
        assert data["name"] == "Deep Research AI Agent API"
        assert data["version"] == "1.0.0"
        assert "endpoints" in data
    
    def test_health_endpoint(self):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
        assert "services" in data
        assert data["version"] == "1.0.0"
    
    def test_ready_endpoint(self):
        """Test readiness check endpoint"""
        response = client.get("/ready")
        # Should return 200 (ready) or 503 (not ready)
        assert response.status_code in [200, 503]
        
        data = response.json()
        assert "ready" in data


class TestAuthentication:
    """Test API authentication"""
    
    def test_missing_api_key(self):
        """Test request without API key is rejected"""
        response = client.post(
            "/api/v1/research",
            json={"query": "test query"}
        )
        assert response.status_code == 401
        assert "API key required" in response.json()["detail"]
    
    def test_invalid_api_key(self):
        """Test invalid API key is rejected"""
        response = client.post(
            "/api/v1/research",
            json={"query": "test query"},
            headers={"X-API-Key": "short"}  # Too short
        )
        assert response.status_code == 401
    
    def test_valid_api_key(self):
        """Test valid API key is accepted"""
        response = client.post(
            "/api/v1/research",
            json={"query": "test query", "max_iterations": 1},
            headers={"X-API-Key": "valid_test_key_123"}  # Development mode accepts 8+ chars
        )
        # Should pass authentication (may fail for other reasons)
        assert response.status_code != 401
    
    def test_master_key(self):
        """Test master API key works"""
        response = client.post(
            "/api/v1/research",
            json={"query": "test query", "max_iterations": 1},
            headers={"X-API-Key": "test_master_key_12345"}
        )
        # Should pass authentication
        assert response.status_code != 401


class TestAPIKeyManager:
    """Test API key management"""
    
    def test_generate_api_key(self):
        """Test API key generation"""
        key = APIKeyManager.generate_api_key()
        assert len(key) == 32
        assert key.isalnum()  # Only alphanumeric characters
    
    def test_hash_api_key(self):
        """Test API key hashing"""
        key = "test_key_123"
        hash1 = APIKeyManager.hash_api_key(key)
        hash2 = APIKeyManager.hash_api_key(key)
        
        # Same key should produce same hash
        assert hash1 == hash2
        
        # Hash should be different from original
        assert hash1 != key
        
        # Different keys should produce different hashes
        hash3 = APIKeyManager.hash_api_key("different_key")
        assert hash1 != hash3
    
    def test_validate_api_key(self):
        """Test API key validation"""
        key = "test_validation_key"
        key_hash = APIKeyManager.hash_api_key(key)
        
        # Valid key should validate
        assert APIKeyManager.validate_api_key(key, key_hash) is True
        
        # Invalid key should not validate
        assert APIKeyManager.validate_api_key("wrong_key", key_hash) is False


class TestResearchEndpoints:
    """Test research API endpoints"""
    
    @pytest.fixture
    def auth_headers(self):
        """Provide authentication headers"""
        return {"X-API-Key": "test_master_key_12345"}
    
    def test_start_research(self, auth_headers):
        """Test starting a research job"""
        response = client.post(
            "/api/v1/research",
            json={
                "query": "What are AI agents?",
                "max_iterations": 2,
                "use_cache": True
            },
            headers=auth_headers
        )
        
        assert response.status_code == 202  # Accepted
        
        data = response.json()
        assert data["success"] is True
        assert "query_id" in data["data"]
        assert data["data"]["status"] == "pending"
    
    def test_research_validation_short_query(self, auth_headers):
        """Test query validation (too short)"""
        response = client.post(
            "/api/v1/research",
            json={"query": "AI"},  # Too short
            headers=auth_headers
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_research_validation_long_query(self, auth_headers):
        """Test query validation (too long)"""
        response = client.post(
            "/api/v1/research",
            json={"query": "A" * 501},  # Too long
            headers=auth_headers
        )
        
        assert response.status_code == 422
    
    def test_research_validation_iterations(self, auth_headers):
        """Test iteration validation"""
        # Too many iterations
        response = client.post(
            "/api/v1/research",
            json={"query": "test query", "max_iterations": 10},
            headers=auth_headers
        )
        assert response.status_code == 422
        
        # Too few iterations
        response = client.post(
            "/api/v1/research",
            json={"query": "test query", "max_iterations": 0},
            headers=auth_headers
        )
        assert response.status_code == 422
    
    def test_get_research_status_not_found(self, auth_headers):
        """Test getting status for non-existent job"""
        response = client.get(
            "/api/v1/research/nonexistent-job-id",
            headers=auth_headers
        )
        
        assert response.status_code == 404


class TestHistoryEndpoints:
    """Test history API endpoints"""
    
    @pytest.fixture
    def auth_headers(self):
        """Provide authentication headers"""
        return {"X-API-Key": "test_master_key_12345"}
    
    def test_get_history(self, auth_headers):
        """Test getting query history"""
        response = client.get(
            "/api/v1/history",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert "queries" in data["data"]
        assert "total" in data["data"]
    
    def test_get_history_pagination(self, auth_headers):
        """Test history pagination"""
        response = client.get(
            "/api/v1/history?page=1&page_size=10",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        
        data = response.json()
        assert "page" in data["data"]
        assert "page_size" in data["data"]
    
    def test_get_history_invalid_pagination(self, auth_headers):
        """Test invalid pagination parameters"""
        response = client.get(
            "/api/v1/history?page_size=1000",  # Too large
            headers=auth_headers
        )
        
        assert response.status_code == 422
    
    def test_delete_history_without_confirmation(self, auth_headers):
        """Test deleting all history without confirmation"""
        response = client.delete(
            "/api/v1/history",
            headers=auth_headers
        )
        
        assert response.status_code == 400
        assert "confirm" in response.json()["detail"].lower()


class TestAnalyticsEndpoints:
    """Test analytics API endpoints"""
    
    @pytest.fixture
    def auth_headers(self):
        """Provide authentication headers"""
        return {"X-API-Key": "test_master_key_12345"}
    
    def test_get_analytics(self, auth_headers):
        """Test getting analytics"""
        response = client.get(
            "/api/v1/analytics",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert "total_queries" in data["data"]
        assert "cache_hit_rate" in data["data"]
    
    def test_get_cache_stats(self, auth_headers):
        """Test getting cache statistics"""
        response = client.get(
            "/api/v1/analytics/cache",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert "hits" in data["data"]
        assert "misses" in data["data"]
    
    def test_clear_cache(self, auth_headers):
        """Test clearing cache"""
        response = client.post(
            "/api/v1/analytics/cache/clear",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
    
    def test_get_recent_queries(self, auth_headers):
        """Test getting recent queries"""
        response = client.get(
            "/api/v1/analytics/recent?limit=5",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert "queries" in data["data"]


class TestRateLimiting:
    """Test rate limiting functionality"""
    
    def test_rate_limit_headers(self):
        """Test rate limit headers are included"""
        response = client.post(
            "/api/v1/research",
            json={"query": "test query", "max_iterations": 1},
            headers={"X-API-Key": "test_key_for_rate_limit"}
        )
        
        # Check rate limit headers (if Redis is available)
        # Headers may not be present if Redis is not running
        if "X-RateLimit-Limit" in response.headers:
            assert int(response.headers["X-RateLimit-Limit"]) > 0
            assert "X-RateLimit-Remaining" in response.headers
            assert "X-RateLimit-Reset" in response.headers


class TestCORS:
    """Test CORS configuration"""
    
    def test_cors_headers(self):
        """Test CORS headers are present"""
        response = client.options("/api/v1/research")
        
        # CORS headers should be present
        assert "access-control-allow-origin" in response.headers
        assert "access-control-allow-methods" in response.headers


class TestErrorHandling:
    """Test error handling"""
    
    @pytest.fixture
    def auth_headers(self):
        """Provide authentication headers"""
        return {"X-API-Key": "test_master_key_12345"}
    
    def test_invalid_json(self, auth_headers):
        """Test invalid JSON is handled"""
        response = client.post(
            "/api/v1/research",
            data="not valid json",
            headers={**auth_headers, "Content-Type": "application/json"}
        )
        
        assert response.status_code == 422
    
    def test_missing_required_fields(self, auth_headers):
        """Test missing required fields"""
        response = client.post(
            "/api/v1/research",
            json={},  # Missing query field
            headers=auth_headers
        )
        
        assert response.status_code == 422


class TestOpenAPI:
    """Test OpenAPI documentation"""
    
    def test_openapi_schema(self):
        """Test OpenAPI schema is available"""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        
        schema = response.json()
        assert "openapi" in schema
        assert "info" in schema
        assert schema["info"]["title"] == "Deep Research AI Agent API"
    
    def test_swagger_docs(self):
        """Test Swagger UI is available"""
        response = client.get("/docs")
        assert response.status_code == 200
    
    def test_redoc_docs(self):
        """Test ReDoc is available"""
        response = client.get("/redoc")
        assert response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
