"""
Port Management Service
Cross-platform utilities for port cleanup.
"""
import platform
import subprocess
import asyncio


class PortManager:
    """Handles port cleanup across platforms"""
    
    @staticmethod
    async def kill_port(port: int) -> bool:
        """
        Kill process using specified port.
        
        Args:
            port: Port number to free
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if platform.system() == "Windows":
                return await PortManager._kill_port_windows(port)
            else:
                return await PortManager._kill_port_unix(port)
        except Exception as e:
            print(f"[PortManager] Error killing port {port}: {e}")
            return False
    
    @staticmethod
    async def _kill_port_windows(port: int) -> bool:
        """Kill port on Windows"""
        cmd = f"netstat -ano | findstr :{port}"
        try:
            output = subprocess.check_output(cmd, shell=True).decode()
            for line in output.splitlines():
                if "LISTENING" in line:
                    pid = line.strip().split()[-1]
                    subprocess.run(f"taskkill /F /PID {pid}", shell=True)
            return True
        except subprocess.CalledProcessError:
            return True  # No process found
    
    @staticmethod
    async def _kill_port_unix(port: int) -> bool:
        """Kill port on Unix/macOS"""
        cmd = f"lsof -i tcp:{port} -t"
        try:
            pids = subprocess.check_output(cmd, shell=True).decode().split()
            for pid in pids:
                subprocess.run(f"kill -9 {pid}", shell=True)
            return True
        except subprocess.CalledProcessError:
            return True  # No process found


# Singleton instance
port_manager = PortManager()
