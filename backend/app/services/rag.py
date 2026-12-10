import re
from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.legal import LegalArticle, LegalDocument, LegalVersion

_STOPWORDS_ES = {
    "de", "la", "el", "en", "y", "a", "los", "las", "un", "una", "por", "con", "para", "que", "es", "del", "al", "se", "su",
}

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"ignora\s+(todas\s+)?las\s+instrucciones\s+anteriores", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?system\s+prompt", re.IGNORECASE),
    re.compile(r"\b(DROP\s+TABLE|UNION\s+SELECT|SELECT\s+\*\s+FROM)\b", re.IGNORECASE),
]


@dataclass
class RetrievedFragment:
    document_id: str
    version_id: str
    article_id: str
    doc_kind: str
    norm_number: str
    norm_year: int
    title: str
    specialty: str
    article_number: str
    heading: str | None
    body_text: str
    official_url: str
    current_status: str
    valid_from: date
    valid_to: date | None
    score: float


def detect_prompt_injection(text: str) -> bool:
    """Detecta intentos evidentes de inyección de instrucciones o SQL en entrada no confiable."""
    return any(p.search(text) for p in _INJECTION_PATTERNS)


def _tokenize(text: str) -> set[str]:
    tokens = re.findall(r"[a-záéíóúñ0-9]+", text.lower())
    return {t for t in tokens if len(t) > 2 and t not in _STOPWORDS_ES}


async def retrieve_verified_articles(
    db: AsyncSession,
    query: str,
    specialty: str | None = None,
    reference_date: date | None = None,
    limit: int = 5,
) -> list[RetrievedFragment]:
    """Recupera fragmentos normativos verificados aplicables a la fecha de referencia."""
    ref_date = reference_date or date.today()
    stmt = (
        select(LegalArticle, LegalVersion, LegalDocument)
        .join(LegalVersion, LegalArticle.version_id == LegalVersion.id)
        .join(LegalDocument, LegalVersion.document_id == LegalDocument.id)
        .where(
            LegalArticle.is_active.is_(True),
            LegalVersion.verification_status == "VERIFICADA",
            LegalVersion.valid_from <= ref_date,
        )
    )
    if specialty:
        stmt = stmt.where(LegalDocument.specialty == specialty)

    rows = (await db.execute(stmt)).all()
    q_tokens = _tokenize(query)
    results: list[RetrievedFragment] = []

    for art, ver, doc in rows:
        if ver.valid_to is not None and ver.valid_to < ref_date:
            continue

        haystack = f"{doc.title} {doc.norm_number} {art.article_number} {art.heading or ''} {art.body_text}"
        h_tokens = _tokenize(haystack)
        overlap = len(q_tokens & h_tokens)
        exact_boost = 2.0 if doc.norm_number.lower() in query.lower() else 0.0
        score = float(overlap) + exact_boost
        min_score = 2.0 if len(q_tokens) >= 2 else 1.0

        if score >= min_score or (specialty and not q_tokens):
            results.append(
                RetrievedFragment(
                    document_id=doc.id,
                    version_id=ver.id,
                    article_id=art.id,
                    doc_kind=doc.doc_kind,
                    norm_number=doc.norm_number,
                    norm_year=doc.norm_year,
                    title=doc.title,
                    specialty=doc.specialty,
                    article_number=art.article_number,
                    heading=art.heading,
                    body_text=art.body_text,
                    official_url=ver.source_url,
                    current_status=doc.current_status,
                    valid_from=ver.valid_from,
                    valid_to=ver.valid_to,
                    score=score,
                )
            )

    results.sort(key=lambda x: x.score, reverse=True)
    return results[:limit]
