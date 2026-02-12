"""
Process Manager Service
Manages Expo development server lifecycle.
"""
import asyncio
import os
from typing import Optional
from ..config import settings


class ProcessManager:
    """Singleton manager for Expo process lifecycle"""
    
    _instance: Optional["ProcessManager"] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._current_process: Optional[asyncio.subprocess.Process] = None
        self._log_queue: asyncio.Queue = asyncio.Queue()
        self._initialized = True
    
    @property
    def current_process(self) -> Optional[asyncio.subprocess.Process]:
        return self._current_process
    
    @property
    def log_queue(self) -> asyncio.Queue:
        return self._log_queue
    
    async def add_log(self, message: str) -> None:
        """Add message to log queue"""
        await self._log_queue.put(message)
    
    async def start_expo(self, command: str) -> asyncio.subprocess.Process:
        """
        Start Expo development server.
        
        Args:
            command: Full command string to execute
            
        Returns:
            The created subprocess
        """
        # Terminate existing process
        if self._current_process:
            await self.stop_expo()
        
        await self.add_log(f"🚀 Starting: {command}")
        
        env = {
            **os.environ,
            "EXPO_NO_BROWSER": "1",
            "BROWSER": "none"
        }
        
        self._current_process = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=settings.project_path,
            env=env
        )
        
        # Start log readers
        asyncio.create_task(self._read_stream(self._current_process.stdout))
        asyncio.create_task(self._read_stream(self._current_process.stderr, prefix="ERROR: "))
        
        return self._current_process
    
    async def stop_expo(self) -> bool:
        """
        Stop current Expo process.
        
        Returns:
            True if stopped successfully
        """
        if not self._current_process:
            return True
            
        try:
            self._current_process.terminate()
            await self.add_log("🛑 Preview stopped.")
            self._current_process = None
            return True
        except Exception as e:
            print(f"[ProcessManager] Terminate error: {e}")
            return False
    
    async def _read_stream(self, stream, prefix: str = "") -> None:
        """Read and log process output stream"""
        while True:
            line = await stream.readline()
            if not line:
                break
            await self.add_log(f"{prefix}{line.decode().strip()}")


# Singleton instance
process_manager = ProcessManager()
