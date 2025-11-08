"""
Analytics API Routes
Endpoints for usage analytics and statistics
"""

from fastapi import APIRouter, Depends
from datetime import datetime, timedelta

from api.models import AnalyticsResponse, CacheStats, APIResponse
from api.auth import verify_api_key
from src.core.database import Database
from src.core.cache import get_cache_client

router = APIRouter()


@router.get("/analytics", response_model=APIResponse)
async def get_analytics(
    api_key: str = Depends(verify_api_key)
):
    """
    Get usage analytics and statistics
    
    **Returns:**
    - Total queries executed
    - Average iterations and duration
    - Cost estimates
    - Cache hit rate
    - Recent activity statistics
    """
    db = Database()
    cache = get_cache_client()
    
    try:
        # Get database statistics
        db_stats = db.get_statistics()
        
        # Get cache statistics
        cache_stats = cache.get_stats()
        
        # Calculate time-based queries
        all_queries = db.get_all_queries()
        now = datetime.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = now - timedelta(days=7)
        
        queries_today = sum(
            1 for q in all_queries
            if datetime.fromisoformat(q["created_at"]) >= today_start
        )
        
        queries_this_week = sum(
            1 for q in all_queries
            if datetime.fromisoformat(q["created_at"]) >= week_start
        )
        
        # Build analytics response
        analytics = AnalyticsResponse(
            total_queries=db_stats["total_queries"],
            total_sources_found=db_stats["total_sources"],
            average_iterations=db_stats["average_iterations"],
            average_duration=0.0,  # Not tracked yet
            cache_hit_rate=cache_stats.get("hit_rate", 0.0) if cache_stats["enabled"] else None,
            total_cost_estimate=db_stats.get("total_cost_estimate", 0.0),
            queries_today=queries_today,
            queries_this_week=queries_this_week
        )
        
        return APIResponse(
            success=True,
            data=analytics.dict(),
            meta={
                "timestamp": datetime.now().isoformat(),
                "cache_enabled": cache_stats["enabled"]
            }
        )
        
    finally:
        db.close()


@router.get("/analytics/cache", response_model=APIResponse)
async def get_cache_analytics(
    api_key: str = Depends(verify_api_key)
):
    """
    Get cache-specific analytics
    
    **Returns:**
    - Cache hit/miss statistics
    - Hit rate percentage
    - Connection status
    """
    cache = get_cache_client()
    cache_stats = cache.get_stats()
    
    cache_response = CacheStats(**cache_stats)
    
    return APIResponse(
        success=True,
        data=cache_response.dict(),
        meta={
            "timestamp": datetime.now().isoformat()
        }
    )


@router.post("/analytics/cache/clear", response_model=APIResponse)
async def clear_cache(
    api_key: str = Depends(verify_api_key)
):
    """
    Clear all cached data
    
    **Returns:**
    - Confirmation of cache clearing
    
    **Warning:** This will force all subsequent queries to hit APIs until cache rebuilds
    """
    cache = get_cache_client()
    
    if not cache.is_connected():
        return APIResponse(
            success=False,
            data={"message": "Cache not available"},
            meta={"cache_enabled": False}
        )
    
    # Clear search and analysis caches
    search_cleared = cache.clear_pattern("search:*")
    analysis_cleared = cache.clear_pattern("analysis:*")
    
    # Clear stats
    cache.clear_stats()
    
    return APIResponse(
        success=True,
        data={
            "message": "Cache cleared successfully",
            "search_keys_cleared": search_cleared,
            "analysis_keys_cleared": analysis_cleared,
            "total_cleared": search_cleared + analysis_cleared
        }
    )


@router.get("/analytics/recent", response_model=APIResponse)
async def get_recent_activity(
    limit: int = 10,
    api_key: str = Depends(verify_api_key)
):
    """
    Get recent query activity
    
    **Parameters:**
    - limit: Number of recent queries to return (default: 10)
    
    **Returns:**
    - List of most recent queries with basic info
    """
    db = Database()
    
    try:
        all_queries = db.get_all_queries()
        
        # Sort by created_at descending
        sorted_queries = sorted(
            all_queries,
            key=lambda x: x["created_at"],
            reverse=True
        )
        
        # Take most recent
        recent = sorted_queries[:limit]
        
        return APIResponse(
            success=True,
            data={
                "recent_queries": [
                    {
                        "id": q["id"],
                        "query": q["query"],
                        "created_at": q["created_at"],
                        "iterations": q["iterations"]
                    }
                    for q in recent
                ]
            },
            meta={
                "count": len(recent),
                "total": len(all_queries)
            }
        )
        
    finally:
        db.close()
