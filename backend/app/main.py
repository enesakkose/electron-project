"""
FastAPI Application Factory
Creates and configures the main application instance.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routers import chat, expo, logs, system


def create_app() -> FastAPI:
    """Create and configure FastAPI application"""
    
    app = FastAPI(
        title="LingoLearn Development Server",
        description="Backend for the LingoLearn development environment",
        version="2.0.0"
    )
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include routers
    app.include_router(chat.router)
    app.include_router(expo.router)
    app.include_router(logs.router)
    app.include_router(system.router)
    
    # Legacy endpoint aliases for backward compatibility
    @app.post("/expo-command")
    async def legacy_expo_command(request: dict):
        from .schemas.expo import CommandRequest, ExpoCommand
        cmd = CommandRequest(command=ExpoCommand(request["command"]))
        return await expo.run_expo_command(cmd)
    
    @app.post("/stop-preview")
    async def legacy_stop_preview():
        return await expo.stop_preview()
    
    @app.get("/system-info")
    async def legacy_system_info():
        return await system.get_system_info()
    
    @app.post("/approve")
    async def legacy_approve(request: dict):
        return await system.approve(request)
    
    @app.get("/logs")
    async def legacy_logs():
        return await logs.stream_logs()
    
    @app.get("/components")
    async def legacy_components():
        return await system.get_components()
    
    return app


# Create app instance
app = create_app()
