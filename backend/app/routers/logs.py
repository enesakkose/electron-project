"""
Logs Router
Handles log streaming via SSE.
"""
from typing import AsyncGenerator
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from ..services.process_manager import process_manager

router = APIRouter(prefix="/logs", tags=["logs"])


@router.get("")
async def stream_logs():
    """Stream logs via Server-Sent Events"""
    async def log_generator() -> AsyncGenerator[str, None]:
        while True:
            log = await process_manager.log_queue.get()
            yield f"data: {log}\n\n"
    
    return StreamingResponse(
        log_generator(),
        media_type="text/event-stream"
    )
