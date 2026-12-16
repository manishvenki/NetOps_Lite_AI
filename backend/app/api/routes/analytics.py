from typing import Any, Dict

from fastapi import APIRouter, Depends

from app.core.security import get_current_user
from app.models.analytics import AnalyticsOverviewResponse
from app.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["Operational Analytics"])


@router.get("/overview", response_model=AnalyticsOverviewResponse)
async def get_overview_analytics(
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await analytics_service.get_analytics_overview(current_user)
