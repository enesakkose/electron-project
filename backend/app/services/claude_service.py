"""
Claude Agent Service
Handles code modification requests through Claude SDK.
"""
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, HookMatcher
from ..config import settings
from ..hooks.safety_hook import safety_hook
from ..schemas.chat import ChatResponse


class ClaudeService:
    """Service for Claude Agent interactions"""
    
    SYSTEM_PROMPT = """Sen LingoLearn projesinde çalışan PRATİK bir React Native asistanısın.
Proje dizini: {project_path}

KURALLAR:
1. Çok kısa konuş. Sadece 'Yaptım', 'Güncelledim' gibi kısa cevaplar ver.
2. Sadece components/screens ve components/ui klasörlerine erişebilirsin.
3. Her işlemden önce dosyayı Read ile oku.
4. Teknik detay verme."""
    
    def __init__(self):
        self._project_path = settings.project_path
    
    def _get_options(self) -> ClaudeAgentOptions:
        """Create Claude agent options"""
        return ClaudeAgentOptions(
            allowed_tools=["Read", "Write", "Bash"],
            cwd=self._project_path,
            permission_mode="bypassPermissions",
            system_prompt=self.SYSTEM_PROMPT.format(project_path=self._project_path),
            hooks={"PreToolUse": [HookMatcher(matcher="Bash", hooks=[safety_hook])]}
        )
    
    async def execute(
        self,
        prompt: str,
        target_files: list[str] = None,
        screenshot_path: str | None = None
    ) -> ChatResponse:
        """
        Execute prompt through Claude agent.
        
        Args:
            prompt: Enhanced prompt to execute
            target_files: Optional list of target files
            screenshot_path: Optional path to saved screenshot file
            
        Returns:
            ChatResponse with results
        """
        # Build full prompt
        parts = [prompt]
        
        if target_files:
            parts.append(f"\nHedef dosyalar: {', '.join(target_files)}")
        
        if screenshot_path:
            parts.append(f"\nKullanıcı bir ekran görüntüsü gönderdi. Dosya yolu: {screenshot_path}")
            parts.append("Lütfen bu ekran görüntüsünü Read tool ile oku ve analiz et.")
        
        parts.append("\n(Lütfen önce ilgili dosyayı oku, sonra değişikliği yap.)")
        
        full_prompt = "".join(parts)
        
        # Detailed logging
        print("\n" + "─" * 60)
        print("🚀 CLAUDE'A GÖNDERİLEN TAM PROMPT:")
        print("─" * 60)
        print(full_prompt)
        print("─" * 60)
        
        responses = []
        pending_confirmation = None
        tool_used = False
        
        try:
            async with ClaudeSDKClient(options=self._get_options()) as client:
                await client.query(full_prompt)
                
                async for message in client.receive_response():
                    message_str = str(message)
                    if "tool_use" in message_str:
                        tool_used = True
                    
                    if hasattr(message, "content"):
                        for block in message.content:
                            if hasattr(block, "text"):
                                responses.append(block.text)
                            
                            block_type = getattr(block, "type", None)
                            if block_type == "tool_use":
                                tool_used = True
                            
                            content_str = str(getattr(block, "content", ""))
                            if "CONFIRM_REQUIRED:" in content_str:
                                pending_confirmation = content_str.split("CONFIRM_REQUIRED:")[1].strip()
            
            full_response = "".join(responses)
            
            # Detailed response logging
            print("\n" + "─" * 60)
            print("🚀 CLAUDE TAM YANIT:")
            print("─" * 60)
            print(full_response)
            print("─" * 60)
            print(f"   tool_used: {tool_used}")
            print(f"   confirmation: {pending_confirmation}")
            print("─" * 60 + "\n")
            
            return ChatResponse(
                responses=[{"role": "ai", "content": [{"text": full_response}]}],
                confirmation=pending_confirmation,
                reload_required=tool_used
            )
            
        except Exception as e:
            print(f"[Claude] Error: {e}")
            raise


# Singleton instance
claude_service = ClaudeService()
