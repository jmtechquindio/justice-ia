import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, SmallInteger, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class LegalSource(Base):
    __tablename__ = "legal_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    entity: Mapped[str] = mapped_column(String(200), nullable=False)
    base_url: Mapped[str] = mapped_column(Text, nullable=False)
    access_method: Mapped[str] = mapped_column(String(50), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class LegalDocument(Base):
    __tablename__ = "legal_documents"
    __table_args__ = (UniqueConstraint("doc_kind", "norm_number", "norm_year", "issuing_entity", name="uq_legal_doc"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("legal_sources.id"), nullable=False)
    doc_kind: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    specialty: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    norm_number: Mapped[str] = mapped_column(String(50), nullable=False)
    norm_year: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    issuing_entity: Mapped[str] = mapped_column(String(200), nullable=False)
    official_url: Mapped[str] = mapped_column(Text, nullable=False)
    current_status: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class LegalVersion(Base):
    __tablename__ = "legal_versions"
    __table_args__ = (UniqueConstraint("document_id", "content_sha256", name="uq_doc_version_hash"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    document_id: Mapped[str] = mapped_column(String(36), ForeignKey("legal_documents.id"), index=True, nullable=False)
    version_label: Mapped[str] = mapped_column(String(120), nullable=False)
    valid_from: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    valid_to: Mapped[date | None] = mapped_column(Date, index=True, nullable=True)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(30), default="VERIFICADA", nullable=False)


class LegalArticle(Base):
    __tablename__ = "legal_articles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    version_id: Mapped[str] = mapped_column(String(36), ForeignKey("legal_versions.id"), index=True, nullable=False)
    article_number: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    heading: Mapped[str | None] = mapped_column(Text, nullable=True)
    body_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class JurisprudenceMetadata(Base):
    __tablename__ = "jurisprudence_metadata"

    document_id: Mapped[str] = mapped_column(String(36), ForeignKey("legal_documents.id"), primary_key=True)
    corporation: Mapped[str] = mapped_column(String(120), nullable=False)
    chamber: Mapped[str | None] = mapped_column(String(120), nullable=True)
    case_docket: Mapped[str | None] = mapped_column(String(80), nullable=True)
    decision_date: Mapped[date] = mapped_column(Date, nullable=False)
    reporting_judge: Mapped[str | None] = mapped_column(String(150), nullable=True)
    legal_issue: Mapped[str] = mapped_column(Text, nullable=False)
    decision_summary: Mapped[str] = mapped_column(Text, nullable=False)
    ratio_decidendi: Mapped[str | None] = mapped_column(Text, nullable=True)
    obiter_dicta: Mapped[str | None] = mapped_column(Text, nullable=True)
    binding_force: Mapped[str] = mapped_column(String(40), nullable=False)


class ResearchRun(Base):
    __tablename__ = "research_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    specialty: Mapped[str | None] = mapped_column(String(60), nullable=True)
    reference_date: Mapped[date] = mapped_column(Date, nullable=False)
    query_sanitized: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class CitationRecord(Base):
    __tablename__ = "citations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    run_id: Mapped[str] = mapped_column(String(36), ForeignKey("research_runs.id"), index=True, nullable=False)
    version_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("legal_versions.id"), nullable=True)
    article_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("legal_articles.id"), nullable=True)
    cited_text: Mapped[str] = mapped_column(Text, nullable=False)
    verification_result: Mapped[str] = mapped_column(String(30), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class AIRequestLog(Base):
    __tablename__ = "ai_requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    run_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("research_runs.id"), nullable=True)
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    http_status: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
