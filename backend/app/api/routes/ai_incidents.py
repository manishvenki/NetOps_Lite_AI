from typing import Any, Dict, List

from fastapi import APIRouter, Depends

from app.core.security import STAFF_ROLES, get_current_user, require_roles
from app.models.ai import (
    IncidentAIAnalysisResponse,
    RCARequest,
    RCAResponse,
    ReviewRecommendationRequest,
)
from app.services import ai_incident_service, rca_service

router = APIRouter(prefix="/ai/incidents", tags=["AI Incident Intelligence & RCA"])


@router.post("/{incident_id}/analyze", response_model=IncidentAIAnalysisResponse)
async def analyze_incident(
    incident_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await ai_incident_service.analyze_incident(incident_id, current_user)


@router.get("/{incident_id}/analyses", response_model=List[IncidentAIAnalysisResponse])
async def get_incident_analyses(
    incident_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await ai_incident_service.list_incident_analyses(incident_id, current_user)


@router.post("/analyses/{analysis_id}/review", response_model=IncidentAIAnalysisResponse)
async def review_analysis_recommendation(
    analysis_id: str,
    payload: ReviewRecommendationRequest,
    current_user: Dict[str, Any] = Depends(require_roles(STAFF_ROLES)),
):
    return await ai_incident_service.review_ai_recommendation(
        analysis_id, payload, current_user
    )


@router.post("/rca", response_model=RCAResponse)
async def generate_root_cause_analysis(
    payload: RCARequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await rca_service.generate_rca(payload, current_user)


@router.get("/{incident_id}/rca", response_model=List[RCAResponse])
async def list_incident_rca(
    incident_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await rca_service.list_incident_rcas(incident_id, current_user)
