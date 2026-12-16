from typing import Any, Dict

from fastapi import APIRouter, Depends

from app.core.security import get_current_user
from app.models.copilot import CopilotChatRequest, CopilotChatResponse
from app.services import copilot_service

router = APIRouter(prefix="/copilot", tags=["IT Operations Copilot"])


@router.post("/chat", response_model=CopilotChatResponse)
async def chat_with_copilot(
    payload: CopilotChatRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await copilot_service.handle_copilot_chat(payload, current_user)
