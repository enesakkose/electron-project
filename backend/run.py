#!/usr/bin/env python3
"""
Entry Point
Run the development server.
"""
import uvicorn
from app.main import app
from app.config import settings

if __name__ == "__main__":
    print(f"🚀 Starting server at http://{settings.host}:{settings.port}")
    print(f"📁 Project path: {settings.project_path}")
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        reload=False
    )
