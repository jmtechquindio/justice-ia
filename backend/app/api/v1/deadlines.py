from datetime import date

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.services.deadlines import RULES_CATALOG, calculate_deadline

router = APIRouter(prefix="/deadlines", tags=["deadlines"])


class DeadlineCalculateRequest(BaseModel):
    rule_code: str
    start_date: date | None = None
    has_unverified_suspensions: bool = False


@router.get("/rules")
def list_deadline_rules() -> list[dict[str, object]]:
    """Lista las reglas deterministas disponibles en el módulo de términos."""
    return [
        {
            "code": r.code,
            "specialty": r.specialty,
            "norm_reference": r.norm_reference,
            "trigger_event": r.trigger_event,
            "unit": r.unit,
            "amount": r.amount,
        }
        for r in RULES_CATALOG.values()
    ]


@router.post("/calculate")
def compute_deadline(payload: DeadlineCalculateRequest) -> dict[str, object]:
    """Ejecuta cálculo determinista de términos (nunca delegado al LLM)."""
    try:
        return calculate_deadline(
            rule_code=payload.rule_code,
            start_date=payload.start_date,
            has_unverified_suspensions=payload.has_unverified_suspensions,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
