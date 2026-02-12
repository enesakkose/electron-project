"""Chat-related Pydantic schemas"""
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """Single chat message"""
    role: str = Field(..., description="Message role: 'user' or 'assistant'")
    content: str = Field(..., description="Message content")


class ChatRequest(BaseModel):
    """Chat API request"""
    prompt: str = Field(..., description="User prompt")
    history: list[ChatMessage] = Field(default_factory=list, description="Chat history")
    screenshot: str | None = Field(default=None, description="Base64 encoded screenshot")
    component_names: list[str] = Field(default_factory=list, description="Component names from current page")
    current_page: str | None = Field(default=None, description="Current page URL from preview")
    dom_text: str | None = Field(default=None, description="Live text captured from the preview DOM")
    is_confirmed: bool = Field(default=False, description="Whether this is a user-confirmed action")


class ChatResponse(BaseModel):
    """Chat API response"""
    responses: list[dict]
    confirmation: str | None = None
    reload_required: bool = Field(default=False, alias="reloadRequired")
    is_risky: bool = Field(default=False, alias="isRisky")
    
    class Config:
        populate_by_name = True


class OpenAIResult(BaseModel):
    """Result from OpenAI pre-processing"""
    risk_level: str = "safe"
    risk_reason: str | None = None
    enhanced_prompt: str
    target_files: list[str] = Field(default_factory=list)
    files_to_read_first: list[str] = Field(default_factory=list)
    action_summary: str = ""
