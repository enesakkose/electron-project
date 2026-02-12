"""
System Router
Handles system info and command approval.
"""
import socket
from fastapi import APIRouter
from ..hooks.safety_hook import approve_command
from ..services.component_scanner import component_scanner

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/info")
async def get_system_info():
    """Get local system information"""
    ip = "127.0.0.1"
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 1))
        ip = s.getsockname()[0]
    except Exception:
        pass
    finally:
        s.close()
    
    return {"local_ip": ip}


@router.post("/approve")
async def approve(request: dict):
    """Approve a pending command"""
    command = request.get("command")
    if command:
        approve_command(command)
    return {"status": "approved"}


@router.get("/components")
async def get_components():
    """Get available UI components, screens, and route mappings"""
    return {
        "components": component_scanner.get_component_names(),
        "screens": component_scanner.get_screen_names(),
        "screen_map": component_scanner.get_screen_map(),
        "route_map": component_scanner.get_route_map()
    }

