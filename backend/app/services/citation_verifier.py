from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.legal import LegalArticle, LegalDocument, LegalVersion


@dataclass
class VerifiedCitation:
    norma: str
    article_number: str | None
    version_id: str | None
    article_id: str | None
    estado_vigencia: str
    verification_status: str  # VERIFICADA | NO_ENCONTRADA | VIGENCIA_INCOMPATIBLE
    official_url: str | None


async def verify_citation_against_db(
    db: AsyncSession,
    norm_number: str,
    norm_year: int,
    article_number: str | None = None,
    reference_date: date | None = None,
) -> VerifiedCitation:
    """Comprueba determinísticamente si una cita existe y está vigente en la fecha de referencia."""
    ref_date = reference_date or date.today()
    doc = (
        await db.execute(
            select(LegalDocument).where(
                LegalDocument.norm_number == norm_number,
                LegalDocument.norm_year == norm_year,
            )
        )
    ).scalar_one_or_none()

    if not doc:
        return VerifiedCitation(
            norma=f"Norma {norm_number} de {norm_year}",
            article_number=article_number,
            version_id=None,
            article_id=None,
            estado_vigencia="DESCONOCIDO",
            verification_status="NO_ENCONTRADA",
            official_url=None,
        )

    versions = (
        await db.execute(select(LegalVersion).where(LegalVersion.document_id == doc.id))
    ).scalars().all()

    valid_versions = [
        v for v in versions if v.valid_from <= ref_date and (v.valid_to is None or v.valid_to >= ref_date)
    ]
    if not valid_versions:
        return VerifiedCitation(
            norma=doc.title,
            article_number=article_number,
            version_id=None,
            article_id=None,
            estado_vigencia=doc.current_status,
            verification_status="VIGENCIA_INCOMPATIBLE",
            official_url=doc.official_url,
        )

    ver = valid_versions[0]
    art_id: str | None = None
    if article_number:
        art = (
            await db.execute(
                select(LegalArticle).where(
                    LegalArticle.version_id == ver.id,
                    LegalArticle.article_number == article_number,
                )
            )
        ).scalar_one_or_none()
        if not art:
            return VerifiedCitation(
                norma=doc.title,
                article_number=article_number,
                version_id=ver.id,
                article_id=None,
                estado_vigencia=doc.current_status,
                verification_status="NO_ENCONTRADA",
                official_url=ver.source_url,
            )
        art_id = art.id

    return VerifiedCitation(
        norma=doc.title,
        article_number=article_number,
        version_id=ver.id,
        article_id=art_id,
        estado_vigencia=doc.current_status,
        verification_status="VERIFICADA",
        official_url=ver.source_url,
    )
