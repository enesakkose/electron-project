#!/usr/bin/env python3
"""
Create OpenAI Assistant
One-time script to create a new assistant.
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
    
    # Create assistant
    client = OpenAI(api_key=settings.openai_api_key)
    
    assistant = client.beta.assistants.create(
        name="LingoLearn UI Assistant",
        instructions=instructions,
        model="gpt-4o-mini"
    )
    
    print("✅ Assistant oluşturuldu!")
    print(f"📋 Assistant ID: {assistant.id}")
    print("Bu ID'yi .env dosyasındaki OPENAI_ASSISTANT_ID'ye ekle.")


if __name__ == "__main__":
    main()
