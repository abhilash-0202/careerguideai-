from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class ChatMessage(BaseModel):
    id: str
    role: str # 'user' | 'assistant' | 'system'
    content: str
    timestamp: str

class ChatSession(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int
    is_pinned: bool = False

class ChatRequest(BaseModel):
    session_id: Optional[str] = Field(None, description="Optional existing session ID")
    message: str = Field(..., min_length=1, description="User query content")

class ChatResponse(BaseModel):
    session_id: str
    user_message: ChatMessage
    assistant_message: ChatMessage
    suggested_actions: List[str] = []

class CreateSessionRequest(BaseModel):
    title: Optional[str] = "New Career Guidance Session"
