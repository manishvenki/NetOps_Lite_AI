from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.audit import write_audit_log
from app.core.security import get_current_user
from app.models.common import PaginatedResponse
from app.models.report import ReportDetailResponse, ReportGenerateRequest, ReportSummary
from app.services import report_service

router = APIRouter(prefix="/reports", tags=["Incident Reports & PDF Export"])


@router.post("/generate", response_model=ReportDetailResponse, status_code=status.HTTP_201_CREATED)
async def generate_report(
    payload: ReportGenerateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await report_service.generate_incident_report(payload, current_user)


@router.get("", response_model=PaginatedResponse[ReportSummary])
async def list_reports(
    incident_id: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    data = await report_service.list_reports(
        current_user=current_user,
        incident_id=incident_id,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(**data)


@router.get("/{report_id}", response_model=ReportDetailResponse)
async def get_report(
    report_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await report_service.get_report_detail(report_id, current_user)


@router.get("/{report_id}/pdf")
async def export_report_pdf(
    report_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    report = await report_service.get_report_detail(report_id, current_user)
    pdf_bytes = report_service.render_report_pdf(report)
    await write_audit_log(
        action="report.export_pdf",
        resource_type="report",
        resource_id=report_id,
        actor=current_user,
        details={"report_ref": report.report_ref},
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{report.report_ref}.pdf"'
        },
    )
