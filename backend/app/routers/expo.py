"""
Expo Router
Handles Expo development server management.
"""
import asyncio
from fastapi import APIRouter, HTTPException
from ..schemas.expo import CommandRequest, CommandResponse, StopResponse, ExpoCommand
from ..services.process_manager import process_manager
from ..services.port_manager import port_manager
from ..config import settings

router = APIRouter(prefix="/expo", tags=["expo"])

# Command mappings
EXPO_COMMANDS = {
    ExpoCommand.IOS: "npx expo start --ios --go",
    ExpoCommand.ANDROID: "npx expo start --android --go",
    ExpoCommand.WEB: "npx expo start --web",
    ExpoCommand.PREBUILD: "npx expo prebuild",
}


@router.post("/command", response_model=CommandResponse)
async def run_expo_command(request: CommandRequest):
    """Start Expo development server with specified target"""
    cmd_str = EXPO_COMMANDS.get(request.command)
    if not cmd_str:
        raise HTTPException(status_code=400, detail="Invalid command")
    
    # Clean up port
    await process_manager.add_log(f"🧹 Cleaning port {settings.expo_port}...")
    await port_manager.kill_port(settings.expo_port)
    await asyncio.sleep(1)
    
    # Start Expo
    await process_manager.start_expo(cmd_str)
    
    return CommandResponse(status="started", command=cmd_str)


@router.post("/stop", response_model=StopResponse)
async def stop_preview():
    """Stop the current Expo preview"""
    print("[Expo] Stopping preview...")
    await process_manager.stop_expo()
    await port_manager.kill_port(settings.expo_port)
    return StopResponse(status="stopped")
