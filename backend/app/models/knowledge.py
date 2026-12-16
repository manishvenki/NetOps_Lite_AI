from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class KnowledgeDocumentResponse(BaseModel):
    id: str
    title: str
    filename: str
    file_format: str
    category: str
    description: str = ""
    tags: List[str] = Field(default_factory=list)
    access_roles: List[str]
    chunk_count: int
    file_size_bytes: int
    uploaded_by: str
    uploaded_by_name: str
    created_at: datetime


class RAGQueryRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=1500)
    category: Optional[str] = None
    top_k: int = Field(default=5, ge=1, le=10)


class RAGCitation(BaseModel):
    document_id: str
    title: str
    category: str
    chunk_index: int
    relevance_score: float
    excerpt: str


class RAGQueryResponse(BaseModel):
    query: str
    answer: str
    sufficient_evidence: bool
    citations: List[RAGCitation] = Field(default_factory=list)
    provider_used: str
    model_used: str
    notice: Optional[str] = None
