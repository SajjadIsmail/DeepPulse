"""
Research API Routes
Endpoints for starting and monitoring research jobs
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from typing import Optional
import uuid
from datetime import datetime
import asyncio

from api.models import (
    ResearchRequest,
    ResearchResponse,
    ResearchJobStatus,
    ResearchStatus,
    APIResponse,
    IterationResult,
    Source
)
from api.auth import verify_api_key, check_rate_limit
from api.websocket import emit_research_event
from src.agent import create_agent
from src.core.database import Database

router = APIRouter()

# In-memory job storage (in production, use Redis or database)
active_jobs = {}


@router.post("/research", response_model=APIResponse, status_code=status.HTTP_202_ACCEPTED)
async def start_research(
    request: ResearchRequest,
    background_tasks: BackgroundTasks,
    api_key: str = Depends(verify_api_key),
    rate_limit: dict = Depends(check_rate_limit)
):
    """
    Start a new research job
    
    Initiates autonomous multi-iteration research on the given query.
    Returns immediately with a job ID - use GET /research/{job_id} to check status.
    
    **Parameters:**
    - query: Research question (3-500 characters)
    - max_iterations: Number of iterations (1-5, default: 3)
    - use_cache: Use cached results if available (default: true)
    
    **Returns:**
    - job_id: Unique identifier for tracking the research job
    - status: Current job status
    - message: Information message
    
    **Rate Limiting:**
    - Free tier: 100 requests/hour
    - Cached results do not count toward limit
    """
    try:
        # Generate unique job ID
        job_id = str(uuid.uuid4())
        
        # Initialize job status
        active_jobs[job_id] = {
            "status": ResearchStatus.PENDING,
            "query": request.query,
            "max_iterations": request.max_iterations,
            "progress": 0,
            "created_at": datetime.now(),
            "result": None
        }
        
        # Start research in background
        background_tasks.add_task(
            run_research,
            job_id,
            request.query,
            request.max_iterations,
            request.use_cache
        )
        
        return APIResponse(
            success=True,
            data={
                "query_id": job_id,
                "status": ResearchStatus.PENDING,
                "message": "Research job started. Use GET /research/{query_id} to check status.",
                "query": request.query,
                "max_iterations": request.max_iterations
            },
            meta={
                "timestamp": datetime.now().isoformat(),
                "estimated_duration": f"{request.max_iterations * 30}-{request.max_iterations * 60} seconds"
            }
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start research: {str(e)}"
        )


@router.get("/research/{query_id}", response_model=APIResponse)
async def get_research_status(
    query_id: str,
    api_key: str = Depends(verify_api_key)
):
    """
    Get research job status and results
    
    Retrieves the current status and results (if completed) of a research job.
    
    **Parameters:**
    - query_id: Job ID returned from POST /research
    
    **Returns:**
    - Status information and results if completed
    
    **Status Values:**
    - pending: Job queued, not started yet
    - processing: Research in progress
    - completed: Research finished successfully
    - failed: Research failed with error
    """
    # Check active jobs first
    if query_id in active_jobs:
        job = active_jobs[query_id]
        
        if job["status"] == ResearchStatus.COMPLETED and job["result"]:
            return APIResponse(
                success=True,
                data=job["result"],
                meta={
                    "timestamp": datetime.now().isoformat(),
                    "cached": False
                }
            )
        else:
            return APIResponse(
                success=True,
                data={
                    "query_id": query_id,
                    "status": job["status"],
                    "progress": job.get("progress", 0),
                    "current_iteration": job.get("current_iteration"),
                    "message": job.get("message", "Processing...")
                },
                meta={
                    "timestamp": datetime.now().isoformat()
                }
            )
    
    # Check database for completed jobs
    db = Database()
    try:
        # Try to find by query (simplified - in production use proper job ID storage)
        queries = db.search_queries("")
        
        # For now, return not found
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Research job not found: {query_id}"
        )
    finally:
        db.close()


async def run_research(
    job_id: str,
    query: str,
    max_iterations: int,
    use_cache: bool = True
):
    """
    Run research in background
    
    Args:
        job_id: Unique job identifier
        query: Research query
        max_iterations: Maximum iterations
        use_cache: Whether to use cache
    """
    try:
        # Update status to processing
        active_jobs[job_id]["status"] = ResearchStatus.PROCESSING
        active_jobs[job_id]["progress"] = 10
        
        # Emit start event
        await emit_research_event(
            query_id=job_id,
            event="research_started",
            data={
                "query": query,
                "max_iterations": max_iterations,
                "use_cache": use_cache
            },
            progress=10
        )
        
        # Create agent and run research
        agent = create_agent()
        
        # Run synchronous research in thread pool
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            lambda: agent.research(query, max_iterations=max_iterations)
        )
        
        # Emit iteration events (if detailed iteration data is available)
        if "iterations" in result:
            for i, iteration in enumerate(result["iterations"], 1):
                progress = 10 + (i / max_iterations) * 80
                
                await emit_research_event(
                    query_id=job_id,
                    event="iteration_completed",
                    data={
                        "iteration": i,
                        "sources_found": len(iteration.get("sources", [])),
                        "analysis_length": len(iteration.get("analysis", ""))
                    },
                    progress=progress
                )
        
        # Format result
        research_result = ResearchResponse(
            query_id=job_id,
            status=ResearchStatus.COMPLETED,
            query=query,
            final_analysis=result.get("analysis", ""),
            iterations_completed=result.get("current_iteration", 0),
            total_sources=len(result.get("sources", [])),
            sources=[Source(title=s["title"], url=s["url"]) for s in result.get("sources", [])],
            created_at=active_jobs[job_id]["created_at"],
            completed_at=datetime.now(),
            duration_seconds=(datetime.now() - active_jobs[job_id]["created_at"]).total_seconds(),
            cached=False
        )
        
        # Update job status
        active_jobs[job_id]["status"] = ResearchStatus.COMPLETED
        active_jobs[job_id]["progress"] = 100
        active_jobs[job_id]["result"] = research_result.dict()
        
        # Emit completion event
        await emit_research_event(
            query_id=job_id,
            event="research_completed",
            data={
                "query": query,
                "iterations_completed": result.get("current_iteration", 0),
                "total_sources": len(result.get("sources", [])),
                "duration_seconds": research_result.duration_seconds
            },
            progress=100
        )
        
        # Save to database
        db = Database()
        try:
            db.save_query(
                query=query,
                analysis=result.get("analysis", ""),
                sources=result.get("sources", []),
                iterations=result.get("current_iteration", 0),
                total_sources=len(result.get("sources", [])),
                metadata={"job_id": job_id}
            )
        finally:
            db.close()
        
    except Exception as e:
        # Update job with error
        active_jobs[job_id]["status"] = ResearchStatus.FAILED
        active_jobs[job_id]["message"] = str(e)
        active_jobs[job_id]["progress"] = 0
        
        # Emit error event
        await emit_research_event(
            query_id=job_id,
            event="error",
            data={
                "error": str(e),
                "query": query
            },
            progress=0
        )
        
        print(f"Research job {job_id} failed: {e}")


@router.delete("/research/{query_id}", response_model=APIResponse)
async def cancel_research(
    query_id: str,
    api_key: str = Depends(verify_api_key)
):
    """
    Cancel a running research job
    
    **Parameters:**
    - query_id: Job ID to cancel
    
    **Returns:**
    - Success message if job was cancelled
    """
    if query_id not in active_jobs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Research job not found: {query_id}"
        )
    
    job = active_jobs[query_id]
    
    if job["status"] in [ResearchStatus.COMPLETED, ResearchStatus.FAILED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel {job['status']} job"
        )
    
    # Mark as cancelled
    job["status"] = ResearchStatus.CANCELLED
    job["message"] = "Job cancelled by user"
    
    return APIResponse(
        success=True,
        data={
            "query_id": query_id,
            "status": ResearchStatus.CANCELLED,
            "message": "Research job cancelled successfully"
        }
    )
