"""
OpenAI Assistant Service
Handles prompt pre-processing and risk analysis.
"""
import json
from openai import OpenAI
from ..config import settings
from ..schemas.chat import OpenAIResult


class OpenAIService:
    """Service for OpenAI Assistant interactions"""
    
    def __init__(self):
        self._client = OpenAI(api_key=settings.openai_api_key)
        self._assistant_id = settings.openai_assistant_id
        self._thread_id = None
    
    def process_prompt(
        self,
        user_prompt: str,
        component_names: list[str] = None,
        page_components: list[str] = None,
        potential_screens: list[dict[str, any]] = None,
        dom_text: str | None = None,
        current_page: str | None = None,
        screen_names: list[str] = None,
        screen_map: dict[str, str] = None,
        route_map: dict[str, str] = None
    ) -> OpenAIResult:
        """
        Process user prompt through OpenAI Assistant.
        
        Args:
            user_prompt: Raw user prompt
            component_names: List of all available UI component names
            page_components: Components specifically detected on the current page
            potential_screens: Likely candidates if specific page not selected
            dom_text: Live textual content from the preview DOM
            current_page: Current page URL from preview
            screen_names: List of available screen names
            screen_map: Mapping of screen names to file paths
            route_map: Mapping of routes to app/ files
            
        Returns:
            OpenAIResult with enhanced prompt and risk analysis
        """
        try:
            # Build enriched message with full project context
            message_parts = []
            
            # Component list (Library)
            if component_names:
                message_parts.append(
                    f"📦 Kütüphanedeki tüm UI componentleri:\n{', '.join(component_names)}"
                )
            
            # Components on the current page
            if page_components:
                message_parts.append(
                    f"🔍 BU SAYFADA tespit edilen bileşenler:\n{', '.join(page_components)}"
                )
            
            # Screen list with file paths
            if screen_map:
                screen_lines = [f"  - {name} → {path}" for name, path in screen_map.items()]
                message_parts.append(
                    f"📱 Projede bulunan ekranlar (screen → dosya yolu):\n" + "\n".join(screen_lines)
                )
            elif screen_names:
                message_parts.append(
                    f"📱 Projede bulunan ekranlar:\n{', '.join(screen_names)}"
                )
            
            # Route map
            if route_map:
                route_lines = [f"  - {route} → {filepath}" for route, filepath in route_map.items()]
                message_parts.append(
                    f"🗺️ Expo Router route haritası (URL → dosya):\n" + "\n".join(route_lines)
                )
            
            # Current page with matched screen
            if current_page:
                # Parse screen name: format is "screen:onboarding" from frontend
                if current_page.startswith("screen:"):
                    screen_name = current_page.replace("screen:", "")
                    page_info = f"📍 Kullanıcının şu an baktığı ekran: {screen_name}"
                    
                    # Find matching screen file path
                    if screen_map and screen_name in screen_map:
                        page_info += f"\n   → Screen dosyası: {screen_map[screen_name]}"
                    
                    # Find matching route file
                    if route_map:
                        for route, filepath in route_map.items():
                            route_name = route.strip("/").split("/")[-1] if route != "/" else ""
                            if route_name == screen_name or screen_name in route_name:
                                page_info += f"\n   → Route dosyası: {filepath}"
                                break
                else:
                    # Fallback: raw URL
                    clean_route = self._extract_route(current_page)
                    page_info = f"📍 Kullanıcının şu an baktığı sayfa: {clean_route}"
            else:
                # Location UNKNOWN or AUTO-DETECTED
                page_info = "📍 Kullanıcının şu an baktığı ekran: [BİLİNMİYOR / SEÇİLMEDİ]"
                if potential_screens:
                    page_info += "\n🔍 OTOMATİK TESPİT (Akıllı eşleşme):"
                    best = potential_screens[0]
                    # If score is very high, be more authoritative
                    if best['score'] >= 5:
                        page_info = f"📍 Kullanıcının şu an baktığı ekran: {best['name']} (YÜKSEK GÜVENLİKLİ OTO-TESPİT)"
                    
                    for p in potential_screens[:3]:
                        comps_str = f" (İçindeki bileşenler: {', '.join(p['components'])})" if p.get('components') else ""
                        page_info += f"\n   → {p['name']} ekranı olabilir (Eşleşme Skoru: {p['score']}){comps_str}"
                    
                    page_info += "\n(Lütfen kullanıcının isteğine ve yukarıdaki eşleşme skorlarına bakarak en uygun ekranı seç.)"
            
            message_parts.append(page_info)

            # Live DOM Content (CRITICAL CONTEXT)
            if dom_text:
                message_parts.append(
                    f"📝 EKRANDAKİ MEVCUT METİNLER (Live DOM):\n\"\"\"\n{dom_text[:1000]}\n\"\"\"\n"
                    "(Bu metinler kullanıcının şu an tam karşısında gördüğü canlı içeriklerdir. Sayfayı doğrulamak için kullan.)"
                )
            
            message_parts.append(f"💬 Kullanıcı isteği: {user_prompt}")
            
            full_message = "\n\n".join(message_parts)
            
            # Log what we're sending
            print("\n" + "─" * 60)
            print("🤖 OPENAI'YE GÖNDERİLEN MESAJ:")
            print("─" * 60)
            print(full_message)
            print("─" * 60)
            
            # Create or reuse thread
            if not self._thread_id:
                new_thread = self._client.beta.threads.create()
                self._thread_id = new_thread.id
            
            # Add message
            self._client.beta.threads.messages.create(
                thread_id=self._thread_id,
                role="user",
                content=full_message
            )
            
            # Run and poll
            run = self._client.beta.threads.runs.create_and_poll(
                thread_id=self._thread_id,
                assistant_id=self._assistant_id
            )
            
            if run.status == "completed":
                messages = self._client.beta.threads.messages.list(thread_id=self._thread_id)
                response = messages.data[0].content[0].text.value
                
                # Log full response
                print("\n" + "─" * 60)
                print("🤖 OPENAI ASSISTANT TAM YANIT:")
                print("─" * 60)
                print(response)
                print("─" * 60 + "\n")
                
                return self._parse_response(response, user_prompt)
            else:
                print(f"[OpenAI] Run status: {run.status}")
                return self._fallback_result(user_prompt)
                
        except Exception as e:
            print(f"[OpenAI] Error: {e}")
            return self._fallback_result(user_prompt)
    
    def _parse_response(self, response: str, original_prompt: str) -> OpenAIResult:
        """Parse JSON from assistant response"""
        try:
            # Extract JSON block
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0].strip()
            elif "{" in response:
                start = response.index("{")
                end = response.rindex("}") + 1
                json_str = response[start:end]
            else:
                json_str = response
            
            data = json.loads(json_str)
            
            # Log parsed result (Restored)
            print("\n" + "─" * 60)
            print("🤖 OPENAI PARSED JSON RESULT:")
            print("─" * 60)
            print(json.dumps(data, indent=2, ensure_ascii=False))
            print("─" * 60 + "\n")
            
            print("🤖 OPENAI RESULT SUMMARY:")
            print(f"   risk_level: {data.get('risk_level', 'safe')}")
            print(f"   target_files: {data.get('target_files', [])}")
            print(f"   action_summary: {data.get('action_summary', '')}")
            
            return OpenAIResult(
                risk_level=data.get("risk_level", "safe"),
                risk_reason=data.get("risk_reason"),
                enhanced_prompt=data.get("enhanced_prompt", original_prompt),
                target_files=data.get("target_files", []),
                files_to_read_first=data.get("files_to_read_first", []),
                action_summary=data.get("action_summary", original_prompt)
            )
        except json.JSONDecodeError:
            return OpenAIResult(
                risk_level="safe",
                enhanced_prompt=response,
                action_summary=original_prompt
            )
    
    def _extract_route(self, url: str) -> str:
        """Extract clean route path from iframe URL"""
        if not url:
            return "/"
        
        # Remove base URL (http://localhost:8081)
        from urllib.parse import urlparse
        parsed = urlparse(url)
        path = parsed.path or "/"
        
        # Clean up
        if path == "" or path == "/":
            return "/"
        
        return path
    
    def _fallback_result(self, prompt: str) -> OpenAIResult:
        """Return fallback result when processing fails"""
        return OpenAIResult(
            risk_level="safe",
            enhanced_prompt=prompt,
            action_summary=prompt
        )


# Singleton instance
openai_service = OpenAIService()
