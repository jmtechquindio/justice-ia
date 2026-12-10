from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import contains_obvious_pii
from app.db.session import get_db
from app.models.legal import AIRequestLog, CitationRecord, ResearchRun
from app.services.ai_gateway import generate_grounded_analysis
from app.services.citation_verifier import verify_citation_against_db
from app.services.rag import detect_prompt_injection, retrieve_verified_articles

router = APIRouter(prefix="/assistant", tags=["assistant"])


class AssistantQueryRequest(BaseModel):
    query: str = Field(min_length=5, max_length=2000)
    specialty: str | None = Field(default=None, max_length=60)
    reference_date: date | None = None
    known_facts: list[str] = Field(default_factory=list, max_length=10)


@router.post("/query")
async def query_assistant(
    payload: AssistantQueryRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    """Atiende consultas jurídicas en formato estructurado de 12 secciones con verificación estricta de citas."""
    if detect_prompt_injection(payload.query):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La consulta contiene patrones no permitidos de inyección de instrucciones.",
        )

    if contains_obvious_pii(payload.query):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Por protección de datos (Ley 1581), no incluyas cédulas, teléfonos ni correos en el modo piloto gratuito.",
        )

    ref_date = payload.reference_date or date.today()
    fragments = await retrieve_verified_articles(
        db=db,
        query=payload.query,
        specialty=payload.specialty,
        reference_date=ref_date,
        limit=5,
    )

    run = ResearchRun(
        user_id=None,
        specialty=payload.specialty,
        reference_date=ref_date,
        query_sanitized=payload.query,
        status="COMPLETADA" if fragments else "INSUFICIENTE",
    )
    db.add(run)
    await db.flush()

    verified_norms: list[dict[str, object]] = []
    for frag in fragments:
        ver = await verify_citation_against_db(
            db=db,
            norm_number=frag.norm_number,
            norm_year=frag.norm_year,
            article_number=frag.article_number,
            reference_date=ref_date,
        )
        if ver.verification_status == "VERIFICADA":
            db.add(
                CitationRecord(
                    run_id=run.id,
                    version_id=ver.version_id,
                    article_id=ver.article_id,
                    cited_text=f"{ver.norma} ({ver.article_number})",
                    verification_result=ver.verification_status,
                )
            )
            verified_norms.append(
                {
                    "norma": f"{ver.norma}, {ver.article_number}",
                    "estado_vigencia": ver.estado_vigencia,
                    "verification_status": ver.verification_status,
                    "official_url": ver.official_url,
                }
            )

    ai_res = await generate_grounded_analysis(payload.query, fragments)
    db.add(
        AIRequestLog(
            run_id=run.id,
            provider=ai_res.provider,
            model_name=ai_res.model_name,
            prompt_tokens=ai_res.prompt_tokens,
            completion_tokens=ai_res.completion_tokens,
            latency_ms=ai_res.latency_ms,
            http_status=ai_res.http_status,
        )
    )
    await db.commit()

    insufficient = len(verified_norms) == 0
    return {
        "run_id": run.id,
        "mode": "BETA_DOCUMENTAL_SIN_REVISION_ABOGADO",
        "reference_date": ref_date.isoformat(),
        "disclaimer": "Orientación jurídica automatizada basada en fuentes oficiales. No sustituye asesoría de un abogado.",
        "sections": {
            "resumen_consulta": payload.query,
            "problema_juridico": (
                "No se identificó evidencia normativa suficiente en el corpus piloto."
                if insufficient
                else f"Orientación preliminar en {payload.specialty or 'área piloto'} al {ref_date.isoformat()}."
            ),
            "hechos_conocidos": payload.known_facts if payload.known_facts else ["Solo el relato suministrado por el usuario (sin soporte documental adjunto)."],
            "informacion_faltante": [
                "Documentos soporte y fechas exactas de ocurrencia/notificación."
            ],
            "normativa_aplicable": verified_norms,
            "jurisprudencia_relevante": [],
            "analisis": ai_res.analysis_text,
            "alternativas_disponibles": (
                ["Reformular la consulta indicando la especialidad piloto o consultar directamente a un abogado."]
                if insufficient
                else ["Verificar términos aplicables en la calculadora determinista antes de radicar actuaciones."]
            ),
            "riesgos": [
                "Vencimiento de términos procesales o administrativos si no se verifica la fecha exacta de notificación."
            ],
            "proximos_pasos": [
                "Revisar las fuentes oficiales enlazadas y validar si requieres representación profesional."
            ],
            "fuentes_consultadas": [n["official_url"] for n in verified_norms if n.get("official_url")],
            "limitaciones": "Especialidad en fase piloto gratuita; sin revisión jurídica humana individual.",
        },
    }
