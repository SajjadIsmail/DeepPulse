"""
Pydantic models for API request/response validation
"""

from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum


class ResearchStatus(str, Enum):
    """Research job status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ResearchRequest(BaseModel):
    """Request model for starting research"""
    query: str = Field(
        ...,
        min_length=3,
        max_length=500,
        description="Research question or topic",
        example="What are the latest developments in quantum computing?"
    )
    max_iterations: int = Field(
        default=3,
        ge=1,
        le=5,
        description="Number of search-analysis iterations (1-5)"
    )
    use_cache: bool = Field(
        default=True,
        description="Whether to use cached results if available"
    )
    
    @validator('query')
    def validate_query(cls, v):
        """Validate query is not empty after stripping"""
        if not v.strip():
            raise ValueError("Query cannot be empty")
        return v.strip()
    
    class Config:
        schema_extra = {
            "example": {
                "query": "What are the environmental impacts of electric vehicles?",
                "max_iterations": 3,
                "use_cache": True
            }
        }


class Source(BaseModel):
    """Source citation model"""
    title: str
    url: str


class IterationResult(BaseModel):
    """Single iteration results"""
    iteration: int
    search_query: str
    analysis: str
    sources_found: int
    cached: bool = False


class ResearchResponse(BaseModel):
    """Response model for research results"""
    query_id: str = Field(..., description="Unique query identifier")
    status: ResearchStatus
    query: str
    final_analysis: Optional[str] = None
    iterations_completed: int
    total_sources: int
    iterations: List[IterationResult] = []
    sources: List[Source] = []
    created_at: datetime
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    cached: bool = Field(default=False, description="Whether results were cached")
    
    class Config:
        schema_extra = {
            "example": {
                "query_id": "550e8400-e29b-41d4-a716-446655440000",
                "status": "completed",
                "query": "What are the latest developments in quantum computing?",
                "final_analysis": "Quantum computing has seen significant advances...",
                "iterations_completed": 3,
                "total_sources": 15,
                "created_at": "2025-10-26T12:00:00",
                "completed_at": "2025-10-26T12:02:30",
                "duration_seconds": 150.5,
                "cached": False
            }
        }


class ResearchJobStatus(BaseModel):
    """Research job status response"""
    query_id: str
    status: ResearchStatus
    progress: int = Field(ge=0, le=100, description="Progress percentage (0-100)")
    current_iteration: Optional[int] = None
    message: Optional[str] = None


class HistoryQuery(BaseModel):
    """Single query from history"""
    id: int
    query: str
    created_at: datetime
    iterations: int
    total_sources: int


class HistoryResponse(BaseModel):
    """Response model for query history"""
    total: int
    queries: List[HistoryQuery]
    page: int = 1
    page_size: int = 10
    
    class Config:
        schema_extra = {
            "example": {
                "total": 42,
                "queries": [
                    {
                        "id": 1,
                        "query": "What is quantum computing?",
                        "created_at": "2025-10-26T10:00:00",
                        "iterations": 3,
                        "total_sources": 12
                    }
                ],
                "page": 1,
                "page_size": 10
            }
        }


class AnalyticsResponse(BaseModel):
    """Response model for analytics data"""
    total_queries: int
    total_sources_found: int
    average_iterations: float
    average_duration: float
    cache_hit_rate: Optional[float] = None
    total_cost_estimate: float
    queries_today: int = 0
    queries_this_week: int = 0
    
    class Config:
        schema_extra = {
            "example": {
                "total_queries": 150,
                "total_sources_found": 1250,
                "average_iterations": 2.8,
                "average_duration": 85.5,
                "cache_hit_rate": 65.4,
                "total_cost_estimate": 12.50,
                "queries_today": 15,
                "queries_this_week": 87
            }
        }


class CacheStats(BaseModel):
    """Cache statistics response"""
    enabled: bool
    connected: bool
    cache_hits: int
    cache_misses: int
    total_requests: int
    hit_rate: float = Field(ge=0, le=100, description="Cache hit rate percentage")
    
    class Config:
        schema_extra = {
            "example": {
                "enabled": True,
                "connected": True,
                "cache_hits": 450,
                "cache_misses": 250,
                "total_requests": 700,
                "hit_rate": 64.3
            }
        }


class ErrorResponse(BaseModel):
    """Error response model"""
    success: bool = False
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None
    
    class Config:
        schema_extra = {
            "example": {
                "success": False,
                "error": "ValidationError",
                "message": "Invalid request parameters",
                "details": {"field": "query", "issue": "Query too short"}
            }
        }


class APIResponse(BaseModel):
    """Generic successful API response"""
    success: bool = True
    data: Any
    meta: Optional[Dict[str, Any]] = None
    
    class Config:
        schema_extra = {
            "example": {
                "success": True,
                "data": {"result": "success"},
                "meta": {
                    "timestamp": "2025-10-26T12:00:00",
                    "duration_ms": 150
                }
            }
        }


class WebSocketMessage(BaseModel):
    """WebSocket message model"""
    type: str = Field(..., description="Message type: iteration_started, search_completed, etc.")
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
    
    class Config:
        schema_extra = {
            "example": {
                "type": "iteration_started",
                "data": {"iteration": 1, "status": "searching"},
                "timestamp": "2025-10-26T12:00:00"
            }
        }
