#!/usr/bin/env python3
"""
Update OpenAI Assistant Instructions
Reads from prompts/assistant_instructions.txt and updates the assistant.
"""
from pathlib import Path
import sys

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from openai import OpenAI
from app.config import settings


def main():
    # Read instructions from file
    prompts_dir = Path(__file__).parent.parent / "prompts"
    instructions_file = prompts_dir / "assistant_instructions.txt"
    
    if not instructions_file.exists():
        print(f"❌ Dosya bulunamadı: {instructions_file}")
        return
    
    instructions = instructions_file.read_text(encoding="utf-8")
    
    # Update assistant
    client = OpenAI(api_key=settings.openai_api_key)
    
    updated = client.beta.assistants.update(
        assistant_id=settings.openai_assistant_id,
        instructions=instructions
    )
    
    print("✅ Assistant güncellendi!")
    print(f"📋 ID: {updated.id}")
    print(f"📝 Kaynak: {instructions_file}")


if __name__ == "__main__":
    main()
