from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.legal import JurisprudenceMetadata, LegalArticle, LegalDocument, LegalVersion

router = APIRouter(tags=["legal"])


@router.get("/legal-documents")
async def list_legal_documents(
    specialty: str | None = Query(default=None),
    doc_kind: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    db: AsyncSession = Depends(get_db),
) -> list[dict[str, object]]:
    """Lista normas y providencias disponibles con filtros por especialidad y vigencia."""
    stmt = select(LegalDocument)
    if specialty:
        stmt = stmt.where(LegalDocument.specialty == specialty)
    if doc_kind:
        stmt = stmt.where(LegalDocument.doc_kind == doc_kind)
    if status_filter:
        stmt = stmt.where(LegalDocument.current_status == status_filter)

    rows = (await db.execute(stmt.order_by(LegalDocument.norm_year.desc()))).scalars().all()
    return [
        {
            "id": d.id,
            "doc_kind": d.doc_kind,
            "specialty": d.specialty,
            "norm_number": d.norm_number,
            "norm_year": d.norm_year,
            "title": d.title,
            "issuing_entity": d.issuing_entity,
            "official_url": d.official_url,
            "current_status": d.current_status,
        }
        for d in rows
    ]


@router.get("/legal-documents/{document_id}/at-date")
async def get_document_at_date(
    document_id: str,
    at_date: date = Query(default_factory=date.today),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    """Reconstruye la versión histórica vigente de una norma para una fecha determinada."""
    doc = (await db.execute(select(LegalDocument).where(LegalDocument.id == document_id))).scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Documento jurídico no encontrado")

    versions = (
        await db.execute(select(LegalVersion).where(LegalVersion.document_id == document_id))
    ).scalars().all()

    matched = [
        v
        for v in versions
        if v.valid_from <= at_date and (v.valid_to is None or v.valid_to >= at_date)
    ]
    if not matched:
        return {
            "document_id": doc.id,
            "title": doc.title,
            "at_date": at_date.isoformat(),
            "applicable": False,
            "reason": "La norma no estaba vigente en la fecha consultada (no expedida aún o derogada).",
            "articles": [],
        }

    version = matched[0]
    articles = (
        await db.execute(select(LegalArticle).where(LegalArticle.version_id == version.id))
    ).scalars().all()

    return {
        "document_id": doc.id,
        "title": doc.title,
        "at_date": at_date.isoformat(),
        "applicable": True,
        "version_id": version.id,
        "version_label": version.version_label,
        "valid_from": version.valid_from.isoformat(),
        "valid_to": version.valid_to.isoformat() if version.valid_to else None,
        "verification_status": version.verification_status,
        "official_url": version.source_url,
        "articles": [
            {
                "id": a.id,
                "article_number": a.article_number,
                "heading": a.heading,
                "body_text": a.body_text,
            }
            for a in articles
        ],
    }


@router.get("/jurisprudence")
async def list_jurisprudence(
    corporation: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[dict[str, object]]:
    """Lista jurisprudencia verificada distinguiendo ratio decidendi, obiter dicta y fuerza vinculante."""
    stmt = select(JurisprudenceMetadata, LegalDocument).join(
        LegalDocument, JurisprudenceMetadata.document_id == LegalDocument.id
    )
    if corporation:
        stmt = stmt.where(JurisprudenceMetadata.corporation == corporation)

    rows = (await db.execute(stmt)).all()
    return [
        {
            "document_id": doc.id,
            "norm_number": doc.norm_number,
            "norm_year": doc.norm_year,
            "title": doc.title,
            "official_url": doc.official_url,
            "corporation": meta.corporation,
            "chamber": meta.chamber,
            "case_docket": meta.case_docket,
            "decision_date": meta.decision_date.isoformat(),
            "legal_issue": meta.legal_issue,
            "decision_summary": meta.decision_summary,
            "ratio_decidendi": meta.ratio_decidendi,
            "obiter_dicta": meta.obiter_dicta,
            "binding_force": meta.binding_force,
        }
        for meta, doc in rows
    ]
