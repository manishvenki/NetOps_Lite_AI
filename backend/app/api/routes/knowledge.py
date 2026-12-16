from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status

from app.core.security import ALL_ROLES, STAFF_ROLES, get_current_user, require_roles
from app.models.common import MessageResponse, PaginatedResponse
from app.models.knowledge import (
    KnowledgeDocumentResponse,
    RAGQueryRequest,
    RAGQueryResponse,
)
from app.services import rag_service

router = APIRouter(prefix="/knowledge", tags=["RAG Knowledge Base"])


@router.post(
    "/documents",
    response_model=KnowledgeDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_knowledge_document(
    file: UploadFile = File(...),
    title: str = Form(default=""),
    category: str = Form(default="Troubleshooting"),
    description: str = Form(default=""),
    tags: str = Form(default=""),
    access_roles: str = Form(default="Administrator,IT Support Engineer,Employee"),
    current_user: Dict[str, Any] = Depends(require_roles(STAFF_ROLES)),
):
    parsed_tags = [t.strip() for t in tags.split(",") if t.strip()]
    parsed_roles = [r.strip() for r in access_roles.split(",") if r.strip()] or list(ALL_ROLES)
    return await rag_service.ingest_document(
        file=file,
        title=title,
        category=category,
        description=description,
        tags=parsed_tags,
        access_roles=parsed_roles,
        current_user=current_user,
    )


@router.get("/documents", response_model=PaginatedResponse[KnowledgeDocumentResponse])
async def list_knowledge_documents(
    category: Optional[str] = None,
    search: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    data = await rag_service.list_documents(
        current_user=current_user,
        category=category,
        search=search,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(**data)


@router.delete("/documents/{doc_id}", response_model=MessageResponse)
async def delete_knowledge_document(
    doc_id: str,
    current_user: Dict[str, Any] = Depends(require_roles(STAFF_ROLES)),
):
    await rag_service.delete_document(doc_id, current_user)
    return MessageResponse(message="Knowledge document deleted successfully")


@router.post("/query", response_model=RAGQueryResponse)
async def query_knowledge_base(
    payload: RAGQueryRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await rag_service.query_knowledge_base(
        query=payload.query,
        current_user=current_user,
        category=payload.category,
        top_k=payload.top_k,
    )
