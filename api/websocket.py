"""
WebSocket Handler for Real-Time Research Progress Updates
Phase 8: Real-time communication via WebSockets

This module provides WebSocket endpoints for streaming research progress
to clients in real-time. Clients can connect to receive live updates about
search results, analysis progress, and research completion.

WebSocket Protocol:
    - Connect: /api/v1/research/{query_id}/stream
    - Events: iteration_started, search_completed, analysis_started, 
              analysis_completed, research_completed, error
    - Message Format: JSON with event, data, timestamp fields

Example Client (JavaScript):
    const ws = new WebSocket('ws://localhost:8000/api/v1/research/{query_id}/stream');
    ws.onmessage = (event) => {
        const message = JSON.parse(event.data);
        console.log(message.event, message.data);
    };
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException
from typing import Dict, List, Set
import json
import logging
import asyncio
from datetime import datetime

from api.models import WebSocketMessage
from api.auth import verify_api_key

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["websocket"])


class ConnectionManager:
    """
    Manages WebSocket connections for research query updates.
    
    Supports multiple clients connected to the same query_id,
    broadcasting events to all subscribed clients.
    """
    
    def __init__(self):
        # Map of query_id -> list of active WebSocket connections
        self.active_connections: Dict[str, List[WebSocket]] = {}
        # Track all connected websockets for cleanup
        self.all_connections: Set[WebSocket] = set()
        # Lock for thread-safe operations
        self._lock = asyncio.Lock()
    
    async def connect(self, query_id: str, websocket: WebSocket):
        """
        Accept and register a new WebSocket connection.
        
        Args:
            query_id: The research query ID to subscribe to
            websocket: The WebSocket connection object
        """
        try:
            await websocket.accept()
            
            async with self._lock:
                if query_id not in self.active_connections:
                    self.active_connections[query_id] = []
                
                self.active_connections[query_id].append(websocket)
                self.all_connections.add(websocket)
            
            logger.info(f"WebSocket connected for query {query_id}. "
                       f"Active connections: {len(self.active_connections[query_id])}")
            
            # Send connection confirmation
            await self.send_personal_message(
                websocket,
                WebSocketMessage(
                    event="connected",
                    data={
                        "query_id": query_id,
                        "message": "Connected to research stream",
                        "connection_time": datetime.utcnow().isoformat()
                    }
                )
            )
            
        except Exception as e:
            logger.error(f"Error connecting WebSocket for query {query_id}: {e}")
            raise
    
    async def disconnect(self, query_id: str, websocket: WebSocket):
        """
        Remove a WebSocket connection.
        
        Args:
            query_id: The research query ID
            websocket: The WebSocket connection to remove
        """
        async with self._lock:
            if query_id in self.active_connections:
                try:
                    self.active_connections[query_id].remove(websocket)
                    if not self.active_connections[query_id]:
                        del self.active_connections[query_id]
                except ValueError:
                    pass  # Connection already removed
            
            self.all_connections.discard(websocket)
        
        logger.info(f"WebSocket disconnected for query {query_id}")
    
    async def send_personal_message(self, websocket: WebSocket, message: WebSocketMessage):
        """
        Send a message to a specific WebSocket connection.
        
        Args:
            websocket: The target WebSocket connection
            message: The message to send
        """
        try:
            message_dict = message.dict()
            message_dict["timestamp"] = datetime.utcnow().isoformat()
            await websocket.send_json(message_dict)
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
    
    async def broadcast(self, query_id: str, message: WebSocketMessage):
        """
        Broadcast a message to all connections subscribed to a query.
        
        Args:
            query_id: The research query ID
            message: The message to broadcast
        """
        if query_id not in self.active_connections:
            logger.debug(f"No active connections for query {query_id}")
            return
        
        message_dict = message.dict()
        message_dict["timestamp"] = datetime.utcnow().isoformat()
        
        # Get current connections (copy to avoid modification during iteration)
        async with self._lock:
            connections = self.active_connections.get(query_id, []).copy()
        
        # Broadcast to all connections
        disconnected = []
        for connection in connections:
            try:
                await connection.send_json(message_dict)
            except Exception as e:
                logger.error(f"Error broadcasting to connection: {e}")
                disconnected.append(connection)
        
        # Clean up disconnected connections
        if disconnected:
            async with self._lock:
                for conn in disconnected:
                    if query_id in self.active_connections:
                        try:
                            self.active_connections[query_id].remove(conn)
                        except ValueError:
                            pass
                    self.all_connections.discard(conn)
    
    async def send_event(
        self,
        query_id: str,
        event: str,
        data: dict,
        progress: float = None
    ):
        """
        Convenience method to send an event to all subscribers.
        
        Args:
            query_id: The research query ID
            event: Event name (e.g., "iteration_started")
            data: Event data
            progress: Optional progress percentage (0-100)
        """
        message = WebSocketMessage(
            event=event,
            data=data,
            progress=progress
        )
        await self.broadcast(query_id, message)
    
    def get_connection_count(self, query_id: str = None) -> int:
        """
        Get the number of active connections.
        
        Args:
            query_id: Optional query ID to count connections for
        
        Returns:
            Number of active connections
        """
        if query_id:
            return len(self.active_connections.get(query_id, []))
        return len(self.all_connections)
    
    async def close_all(self):
        """Close all active WebSocket connections (for shutdown)."""
        async with self._lock:
            for connections in self.active_connections.values():
                for connection in connections:
                    try:
                        await connection.close()
                    except Exception as e:
                        logger.error(f"Error closing connection: {e}")
            
            self.active_connections.clear()
            self.all_connections.clear()


# Global connection manager instance
manager = ConnectionManager()


@router.websocket("/research/{query_id}/stream")
async def research_stream(
    websocket: WebSocket,
    query_id: str
):
    """
    WebSocket endpoint for streaming research progress.
    
    Connect to this endpoint to receive real-time updates about a research query.
    
    **Connection URL:** ws://localhost:8000/api/v1/research/{query_id}/stream
    
    **Events:**
    - `connected`: Connection established
    - `iteration_started`: New research iteration started
    - `search_completed`: Web search completed
    - `analysis_started`: Analysis started
    - `analysis_completed`: Analysis completed
    - `research_completed`: All research finished
    - `error`: An error occurred
    - `cancelled`: Research was cancelled
    
    **Message Format:**
    ```json
    {
        "event": "iteration_started",
        "data": {
            "iteration": 1,
            "query": "research topic"
        },
        "progress": 25.0,
        "timestamp": "2024-01-15T10:30:00Z"
    }
    ```
    
    Args:
        query_id: The research query ID to stream updates for
    
    Note:
        Authentication via X-API-Key header in WebSocket upgrade request.
        Most WebSocket clients support setting headers.
    """
    await manager.connect(query_id, websocket)
    
    try:
        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Receive messages from client (e.g., ping/pong, commands)
                data = await websocket.receive_text()
                
                try:
                    message = json.loads(data)
                    
                    # Handle client commands
                    if message.get("type") == "ping":
                        await manager.send_personal_message(
                            websocket,
                            WebSocketMessage(
                                event="pong",
                                data={"message": "Connection alive"}
                            )
                        )
                    
                    elif message.get("type") == "subscribe":
                        # Already subscribed, just acknowledge
                        await manager.send_personal_message(
                            websocket,
                            WebSocketMessage(
                                event="subscribed",
                                data={"query_id": query_id}
                            )
                        )
                    
                except json.JSONDecodeError:
                    logger.warning(f"Received non-JSON message: {data}")
                
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"Error in WebSocket message loop: {e}")
                break
    
    finally:
        await manager.disconnect(query_id, websocket)


@router.get("/research/{query_id}/connections")
async def get_connection_count(
    query_id: str,
    api_key: str = Depends(verify_api_key)
):
    """
    Get the number of active WebSocket connections for a query.
    
    Args:
        query_id: The research query ID
    
    Returns:
        Dictionary with connection count
    """
    count = manager.get_connection_count(query_id)
    total = manager.get_connection_count()
    
    return {
        "query_id": query_id,
        "connections": count,
        "total_connections": total,
        "timestamp": datetime.utcnow().isoformat()
    }


# Helper function to emit events during research
async def emit_research_event(
    query_id: str,
    event: str,
    data: dict,
    progress: float = None
):
    """
    Emit a research event to all connected WebSocket clients.
    
    This function should be called from the research execution code
    to notify clients about progress.
    
    Args:
        query_id: The research query ID
        event: Event name
        data: Event data
        progress: Optional progress percentage (0-100)
    
    Example:
        await emit_research_event(
            query_id="abc-123",
            event="iteration_started",
            data={"iteration": 1, "query": "AI agents"},
            progress=25.0
        )
    """
    try:
        await manager.send_event(query_id, event, data, progress)
        logger.debug(f"Emitted event '{event}' for query {query_id}")
    except Exception as e:
        logger.error(f"Error emitting event '{event}' for query {query_id}: {e}")


# Export for use in other modules
__all__ = ["router", "manager", "emit_research_event"]
