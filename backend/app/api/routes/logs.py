from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status

from app.core.security import get_current_user
from app.models.common import PaginatedResponse
from app.models.log_analysis import (
    LogAnalysisDetailResponse,
    LogAnalysisSummary,
    ModelEvaluationResponse,
)
from app.services import log_intelligence_service
from app.services.anomaly_service import anomaly_service

router = APIRouter(prefix="/logs", tags=["Log Intelligence & ML Anomaly Detection"])


@router.post("/analyze", response_model=LogAnalysisDetailResponse, status_code=status.HTTP_201_CREATED)
async def upload_and_analyze_log(
    file: UploadFile = File(...),
    incident_id: Optional[str] = Form(default=None),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await log_intelligence_service.analyze_uploaded_log(
        file=file, current_user=current_user, incident_id=incident_id
    )


@router.get("", response_model=PaginatedResponse[LogAnalysisSummary])
async def list_log_jobs(
    incident_id: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    data = await log_intelligence_service.list_log_jobs(
        current_user=current_user,
        incident_id=incident_id,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(**data)


@router.get("/model/evaluation", response_model=ModelEvaluationResponse)
async def evaluate_anomaly_model(
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    metrics = anomaly_service.evaluate_model()
    return ModelEvaluationResponse(**metrics)


@router.get("/{job_id}", response_model=LogAnalysisDetailResponse)
async def get_log_job(
    job_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await log_intelligence_service.get_log_job_detail(job_id, current_user)
