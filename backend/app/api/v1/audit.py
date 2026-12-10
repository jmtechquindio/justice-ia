from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_roles
from app.db.session import get_db
from app.models.auth import AuditEvent, User

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/events")
async def list_audit_events(
    limit: int = Query(default=50, ge=1, le=200),
    _: User = Depends(require_roles("AUDITOR", "ADMIN")),
    db: AsyncSession = Depends(get_db),
) -> list[dict[str, object]]:
    """Consulta de bitácora de auditoría (solo lectura para AUDITOR/ADMIN)."""
    rows = (
        await db.execute(select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit))
    ).scalars().all()
    return [
        {
            "id": ev.id,
            "actor_user_id": ev.actor_user_id,
            "event_type": ev.event_type,
            "outcome": ev.outcome,
            "detail": ev.detail,
            "created_at": ev.created_at.isoformat(),
        }
        for ev in rows
    ]
