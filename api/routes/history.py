"""
History API Routes
Endpoints for query history management
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Optional

from api.models import HistoryResponse, HistoryQuery, APIResponse
from api.auth import verify_api_key
from src.core.database import Database
from datetime import datetime

router = APIRouter()


@router.get("/history", response_model=APIResponse)
async def get_history(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search query text"),
    api_key: str = Depends(verify_api_key)
):
    """
    Get query history with pagination
    
    **Parameters:**
    - page: Page number (default: 1)
    - page_size: Items per page (1-100, default: 10)
    - search: Optional search filter
    
    **Returns:**
    - List of historical queries with metadata
    - Pagination information
    """
    db = Database()
    try:
        # Get all queries (filtered if search provided)
        all_queries = db.search_queries(search or "")
        
        # Calculate pagination
        total = len(all_queries)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        
        # Get page of results
        page_queries = all_queries[start_idx:end_idx]
        
        # Format response
        history_items = [
            HistoryQuery(
                id=q["id"],
                query=q["query"],
                created_at=datetime.fromisoformat(q["created_at"]),
                iterations=q["iterations"],
                total_sources=q["total_sources"]
            )
            for q in page_queries
        ]
        
        history_response = HistoryResponse(
            total=total,
            queries=history_items,
            page=page,
            page_size=page_size
        )
        
        return APIResponse(
            success=True,
            data=history_response.dict(),
            meta={
                "total_pages": (total + page_size - 1) // page_size,
                "has_next": end_idx < total,
                "has_prev": page > 1
            }
        )
        
    finally:
        db.close()


@router.get("/history/{query_id}", response_model=APIResponse)
async def get_history_item(
    query_id: int,
    api_key: str = Depends(verify_api_key)
):
    """
    Get detailed information for a specific query
    
    **Parameters:**
    - query_id: Database ID of the query
    
    **Returns:**
    - Full query details including analysis and sources
    """
    db = Database()
    try:
        query = db.get_query(query_id)
        
        if not query:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Query not found: {query_id}"
            )
        
        return APIResponse(
            success=True,
            data=query
        )
        
    finally:
        db.close()


@router.delete("/history/{query_id}", response_model=APIResponse)
async def delete_history_item(
    query_id: int,
    api_key: str = Depends(verify_api_key)
):
    """
    Delete a query from history
    
    **Parameters:**
    - query_id: Database ID of the query to delete
    
    **Returns:**
    - Success confirmation
    """
    db = Database()
    try:
        success = db.delete_query(query_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Query not found: {query_id}"
            )
        
        return APIResponse(
            success=True,
            data={
                "message": "Query deleted successfully",
                "query_id": query_id
            }
        )
        
    finally:
        db.close()


@router.delete("/history", response_model=APIResponse)
async def clear_history(
    confirm: bool = Query(False, description="Confirm deletion of all history"),
    api_key: str = Depends(verify_api_key)
):
    """
    Clear all query history (requires confirmation)
    
    **Parameters:**
    - confirm: Must be true to proceed with deletion
    
    **Returns:**
    - Number of queries deleted
    
    **Warning:** This action cannot be undone!
    """
    if not confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Confirmation required. Set confirm=true to delete all history."
        )
    
    db = Database()
    try:
        # Get count before deletion
        all_queries = db.get_all_queries()
        count = len(all_queries)
        
        # Delete all
        for query in all_queries:
            db.delete_query(query["id"])
        
        return APIResponse(
            success=True,
            data={
                "message": "All history cleared",
                "deleted_count": count
            }
        )
        
    finally:
        db.close()
