"""
Safety Hook for Bash Commands
Intercepts potentially destructive commands and requires confirmation.
"""
from typing import Set

# Commands that have been approved
_allowed_commands: Set[str] = set()

# Forbidden command patterns
FORBIDDEN_PATTERNS = ["rm ", "delete ", "format ", "shutdown"]


async def safety_hook(input_data: dict, tool_use_id: str, context: dict) -> dict:
    """
    Pre-use hook for Bash commands.
    
    Args:
        input_data: Tool input data
        tool_use_id: Unique tool use identifier
        context: Hook context
        
    Returns:
        Empty dict to allow, or deny response
    """
    if input_data.get("tool_name") != "Bash":
        return {}
    
    tool_input = input_data.get("tool_input", {})
    command = tool_input.get("command", "")
    
    if not command:
        return {}
    
    # Check for forbidden patterns
    if any(pattern in command.lower() for pattern in FORBIDDEN_PATTERNS):
        # Check if already approved
        if command in _allowed_commands:
            _allowed_commands.remove(command)
            return {}
        
        # Request confirmation
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": f"CONFIRM_REQUIRED:{command}",
            }
        }
    
    return {}


def approve_command(command: str) -> None:
    """Add command to allowed list"""
    _allowed_commands.add(command)


def get_allowed_commands() -> Set[str]:
    """Get currently allowed commands"""
    return _allowed_commands.copy()
