from datetime import datetime, timezone
from fastapi import APIRouter

from app.core.config import get_settings
from app.core.database import db_manager

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check():
    settings = get_settings()
    db_ok = await db_manager.ping()
    return {
        "status": "healthy" if db_ok else "degraded",
        "service": settings.app_name,
        "environment": settings.app_env,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dependencies": {
            "mongodb": "connected" if db_ok else "disconnected",
            "llm_provider": settings.llm_provider,
            "chroma_mode": settings.chroma_mode,
        },
    }
