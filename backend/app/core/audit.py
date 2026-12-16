from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.core.database import get_db


async def write_audit_log(
    action: str,
    resource_type: str,
    actor: Optional[Dict[str, Any]] = None,
    resource_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
) -> None:
    """Persist security and operational audit events into audit_logs collection."""
    db = get_db()
    record = {
        "action": action,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "actor_id": actor.get("id") if actor else None,
        "actor_email": actor.get("email") if actor else "system",
        "actor_role": actor.get("role") if actor else "System",
        "details": details or {},
        "ip_address": ip_address,
        "created_at": datetime.now(timezone.utc),
    }
    await db.audit_logs.insert_one(record)
