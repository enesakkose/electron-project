"""
Chat Router
Handles AI chat interactions.
"""
import base64
import uuid
from pathlib import Path
from fastapi import APIRouter, HTTPException
from ..schemas.chat import ChatRequest, ChatResponse, OpenAIResult
from ..services.openai_service import openai_service
from ..services.claude_service import claude_service
from ..services.component_scanner import component_scanner

router = APIRouter(prefix="/chat", tags=["chat"])

# Screenshots directory
SCREENSHOTS_DIR = Path(__file__).parent.parent.parent / "screenshots"
SCREENSHOTS_DIR.mkdir(exist_ok=True)


def _save_screenshot(base64_data: str) -> str:
    """Save base64 screenshot to disk and return the file path."""
    try:
        # Remove data URL prefix if present
        if "," in base64_data:
            base64_data = base64_data.split(",")[1]
        
        image_bytes = base64.b64decode(base64_data)
        filename = f"screenshot_{uuid.uuid4().hex[:8]}.png"
        filepath = SCREENSHOTS_DIR / filename
        filepath.write_bytes(image_bytes)
        
        print(f"📸 Screenshot kaydedildi: {filepath}")
        return str(filepath)
    except Exception as e:
        print(f"📸 Screenshot kaydetme hatası: {e}")
        return None


@router.post("", response_model=None)
async def chat(request: ChatRequest):
    """
    Process chat message through OpenAI → Claude pipeline.
    
    1. OpenAI Assistant enhances prompt and analyzes risk
    2. If risky, return warning with confirmation request
    3. If safe, execute through Claude Agent
    """
    # Fetch project structure (server-side, always fresh)
    screen_names = component_scanner.get_screen_names()
    screen_map = component_scanner.get_screen_map()
    route_map = component_scanner.get_route_map()
    
    # Step 1: Detect Page-Specific Components or Suggest Possible Screens
    page_components = []
    page_file = None
    potential_screens = []
    
    if request.current_page:
        # Handle 'screen:name' format from frontend
        if request.current_page.startswith("screen:"):
            screen_name = request.current_page.split(":", 1)[1]
            page_file = screen_map.get(screen_name)
        
        if page_file:
            page_components = component_scanner.get_used_components_in_file(page_file)
    else:
        # AUTO DETECTION: Use dom_text if available, fallback to prompt keywords
        search_keywords = []
        raw_text = request.dom_text or request.prompt
        if raw_text:
            # Clean text: remove common UI noise and stop words
            noise = ["null", "undefined", "true", "false", "[object", "object]", "{", "}", "\"", "'"]
            words = raw_text.replace("\n", " ").replace("\t", " ").split()
            search_keywords = [
                w.strip(".,!?:;\"'()[]{}") 
                for w in words 
                if len(w) > 3 and w.lower() not in noise
            ]
            
        if search_keywords:
            potential_screens = component_scanner.find_possible_screens_by_content(search_keywords)
            # If we have a clear winner (score >= 3 or at least 2 points ahead of others)
            if potential_screens:
                best = potential_screens[0]
                is_clear_winner = False
                if len(potential_screens) == 1 and best['score'] >= 2:
                    is_clear_winner = True
                elif len(potential_screens) > 1 and (best['score'] - potential_screens[1]['score']) >= 2:
                    is_clear_winner = True
                elif best['score'] >= 5: # Very high score is always a winner
                    is_clear_winner = True

                if is_clear_winner:
                    page_file = best['path']
                    # Promotion!
                    request.current_page = f"screen:{best['name']}"
                    page_components = component_scanner.get_used_components_in_file(page_file)
                    print(f"🎯 OTO-TESPİT KESİN EŞLEŞME: {best['name']} (Skor: {best['score']})")
                else:
                    print(f"🔍 OTO-TESPİT BELİRSİZ (En iyi: {best['name']}, Skor: {best['score']})")


    # ════════════════════════════════════════════════════════════
    # ═══════════════ PIPELINE START ═══════════════
    # ════════════════════════════════════════════════════════════
    print("\n" + "═" * 60)
    print("🚀 YENİ İSTEK BAŞLADI")
    print("═" * 60)
    print(f"📝 USER PROMPT: {request.prompt}")
    print(f"📍 CURRENT PAGE: {request.current_page or 'SEÇİLMEDİ'}")
    
    if page_file:
        print(f"📄 PAGE FILE: {page_file}")
    elif potential_screens:
        print(f"🔍 POTANSİYEL EKRANLAR (Oto-tespit):")
        for p in potential_screens[:3]: # Show top 3
            comps_str = f" (Bileşenler: {', '.join(p['components'])})" if p.get('components') else ""
            print(f"   → {p['name']}{comps_str} (Skor: {p['score']})")
    
    print(f"🔍 PAGE COMPONENTS: {', '.join(page_components) if page_components else 'tespit edilemedi'}")
    print(f"🧩 ALL COMPONENTS: {', '.join(request.component_names) if request.component_names else 'yok'}")
    print(f"📱 ALL SCREENS: {len(screen_names)} screens")
    print(f"📸 SCREENSHOT: {'var' if request.screenshot else 'yok'}")
    print(f"📝 LIVE DOM TEXT: {len(request.dom_text)} chars" if request.dom_text else "📝 LIVE DOM TEXT: yok")
    print("═" * 60 + "\n")
    
    # Step 0: Save screenshot to disk if provided
    screenshot_path = None
    if request.screenshot:
        screenshot_path = _save_screenshot(request.screenshot)
    
    # Step 1: OpenAI pre-processing (NO image, full project context)
    # Pass detected page components separately for better awareness
    openai_result = openai_service.process_prompt(
        user_prompt=request.prompt,
        component_names=request.component_names,
        page_components=page_components,
        potential_screens=potential_screens,
        dom_text=request.dom_text,
        current_page=request.current_page,
        screen_names=screen_names,
        screen_map=screen_map,
        route_map=route_map
    )

    
    # Step 2: Risk check
    if openai_result.risk_level == "risky" and not request.is_confirmed:
        print("\n⚠️ RİSKLİ İŞLEM TESPİT EDİLDİ")
        print(f"   Sebep: {openai_result.risk_reason}")
        print("═══════════════ PIPELINE END (RISKY) ═══════════════\n")
        return {
            "responses": [{"role": "ai", "content": [{"text": f"⚠️ [RİSKLİ İŞLEM]\n{openai_result.risk_reason or 'Bu işlem riskli olabilir.'}\n\nDevam etmek istiyor musunuz?"}]}],
            "confirmation": request.prompt,
            "reloadRequired": False,
            "isRisky": True
        }
    
    if request.is_confirmed:
        print("✅ Kullanıcı onaylı işlem, risk kontrolü (arayüzde) atlanıyor.")
    
    # Step 3: Execute through Claude (with screenshot path if available)
    try:
        response = await claude_service.execute(
            prompt=openai_result.enhanced_prompt,
            target_files=openai_result.target_files,
            screenshot_path=screenshot_path
        )
        
        print("\n" + "═" * 60)
        print("═══════════════ PIPELINE END (SUCCESS) ═══════════════")
        print("═" * 60 + "\n")
        
        return {
            "responses": response.responses,
            "confirmation": response.confirmation,
            "reloadRequired": response.reload_required
        }
    except Exception as e:
        print(f"\n❌ PIPELINE ERROR: {e}")
        print("═══════════════ PIPELINE END (ERROR) ═══════════════\n")
        raise HTTPException(status_code=500, detail=str(e))
