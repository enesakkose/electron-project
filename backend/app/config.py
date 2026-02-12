"""
Application Configuration
Loads settings from environment variables with validation.
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache
from pathlib import Path
import os
from dotenv import load_dotenv

# Load .env from multiple possible locations
backend_env = Path(__file__).parent.parent.parent / ".env"
root_env = Path(__file__).parent.parent.parent.parent / ".env"

if backend_env.exists():
    load_dotenv(backend_env)
elif root_env.exists():
    load_dotenv(root_env)


class Settings(BaseSettings):
    """Application settings loaded from .env file"""
    
    # API Keys
    anthropic_api_key: str = Field(
        default=os.getenv("ANTHROPIC_API_KEY", ""),
        alias="ANTHROPIC_API_KEY"
    )
    openai_api_key: str = Field(
        default=os.getenv("OPENAI_API_KEY", ""),
        alias="OPENAI_API_KEY"
    )
    
    # OpenAI Assistant
    openai_assistant_id: str = Field(
        default="asst_KwOhEPsKc3KAwGNxmksTsnz4",
        alias="OPENAI_ASSISTANT_ID"
    )
    
    # Project Configuration
    project_path: str = Field(
        default="/Users/enesakkose/Desktop/apps/rast/lingolearn",
        alias="PROJECT_PATH"
    )
    
    # Server Configuration
    host: str = Field(default="127.0.0.1", alias="HOST")
    port: int = Field(default=8000, alias="PORT")
    expo_port: int = Field(default=8081, alias="EXPO_PORT")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


# Convenience export
settings = get_settings()
