from typing import Any, Dict

from fastapi import APIRouter, Depends

from app.core.config import get_settings
from app.core.security import STAFF_ROLES, get_current_user, require_roles
from app.services.anomaly_service import DOCUMENTED_THRESHOLDS

router = APIRouter(prefix="/settings", tags=["Platform Settings"])


@router.get("/runtime")
async def get_runtime_settings(
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Return non-sensitive platform configuration for the Settings view. Never exposes secrets."""
    s = get_settings()
    provider = s.llm_provider.lower()
    provider_configured = (
        (provider == "openai" and bool(s.openai_api_key.strip()))
        or (provider == "gemini" and bool(s.gemini_api_key.strip()))
        or (provider == "anthropic" and bool(s.anthropic_api_key.strip()))
        or (provider == "ollama" and bool(s.ollama_base_url.strip()))
    )
    return {
        "app_name": s.app_name,
        "environment": s.app_env,
        "llm": {
            "provider": s.llm_provider,
            "model": s.llm_model,
            "temperature": s.llm_temperature,
            "external_provider_configured": provider_configured,
            "fallback_mode_active": not provider_configured or provider == "heuristic",
        },
        "rag": {
            "chroma_mode": s.chroma_mode,
            "collection_name": s.chroma_collection_name,
            "embedding_provider": s.embedding_provider,
            "embedding_model": s.embedding_model_name,
        },
        "security": {
            "redact_sensitive_data": s.redact_sensitive_data,
            "rate_limit_rpm": s.rate_limit_requests_per_minute,
            "access_token_expire_minutes": s.access_token_expire_minutes,
            "refresh_token_expire_days": s.refresh_token_expire_days,
            "max_log_upload_mb": s.max_log_upload_mb,
            "max_doc_upload_mb": s.max_doc_upload_mb,
            "max_attachment_upload_mb": s.max_attachment_upload_mb,
        },
        "ml_thresholds": DOCUMENTED_THRESHOLDS if current_user["role"] in STAFF_ROLES else None,
    }
