"""Expo-related Pydantic schemas"""
from pydantic import BaseModel, Field
from enum import Enum


class ExpoCommand(str, Enum):
    """Available Expo commands"""
    IOS = "ios"
    ANDROID = "android"
    WEB = "web"
    PREBUILD = "prebuild"


class CommandRequest(BaseModel):
    """Expo command request"""
    command: ExpoCommand = Field(..., description="Expo command to run")


class CommandResponse(BaseModel):
    """Expo command response"""
    status: str
    command: str | None = None


class StopResponse(BaseModel):
    """Stop preview response"""
    status: str = "stopped"
