from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class CopilotMessage(BaseModel):
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str = Field(..., min_length=1, max_length=4000)


class CopilotChatRequest(BaseModel):
    message: str = Field(..., min_length=2, max_length=2000)
    incident_id: Optional[str] = None
    history: List[CopilotMessage] = Field(default_factory=list, max_length=12)


class ToolExecutionRecord(BaseModel):
    tool_name: str
    summary: str
    record_count: int = 0


class CopilotChatResponse(BaseModel):
    answer: str
    tools_invoked: List[ToolExecutionRecord] = Field(default_factory=list)
    referenced_incidents: List[Dict[str, Any]] = Field(default_factory=list)
    referenced_documents: List[Dict[str, Any]] = Field(default_factory=list)
    provider_used: str
    model_used: str
    safety_notice: Optional[str] = None
    timestamp: datetime
