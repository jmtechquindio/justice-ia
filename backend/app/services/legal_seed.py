import hashlib
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.legal import (
    JurisprudenceMetadata,
    LegalArticle,
    LegalDocument,
    LegalSource,
    LegalVersion,
)


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


async def seed_pilot_legal_corpus(db: AsyncSession) -> None:
    """Carga idempotente del corpus jurídico piloto oficial para Colombia (4 especialidades)."""
    existing = (await db.execute(select(LegalSource).limit(1))).scalar_one_or_none()
    if existing:
        return

    src_suin = LegalSource(
        code="SUIN_JURISCOL",
        name="Sistema Único de Información Normativa (SUIN-Juriscol)",
        entity="Ministerio de Justicia y del Derecho",
        base_url="https://www.suin-juriscol.gov.co",
        access_method="DATOS_ABIERTOS_Y_CURADURIA",
    )
    src_senado = LegalSource(
        code="SENADO_LEYES",
        name="Secretaría del Senado - Leyes",
        entity="Congreso de la República de Colombia",
        base_url="https://leyes.senado.gov.co",
        access_method="WEB_CURATED",
    )
    src_corte = LegalSource(
        code="CORTE_CONSTITUCIONAL",
        name="Relatoría Corte Constitucional",
        entity="Corte Constitucional de Colombia",
        base_url="https://www.corteconstitucional.gov.co",
        access_method="DATOS_ABIERTOS_Y_CURADURIA",
    )
    db.add_all([src_suin, src_senado, src_corte])
    await db.flush()

    corpus = [
        {
            "source": src_senado,
            "doc_kind": "CONSTITUCION",
            "specialty": "CONSTITUCIONAL_PETICION",
            "norm_number": "1991",
            "norm_year": 1991,
            "title": "Constitución Política de Colombia",
            "issuing_entity": "Asamblea Nacional Constituyente",
            "official_url": "https://leyes.senado.gov.co/proyectos/images/documentos/Textos%20Radicados/proyectos%20de%20ley/2018%20-%202019/PL%20001-18%20Constitucion%20Politica.pdf",
            "current_status": "VIGENTE",
            "version_label": "Texto vigente 1991",
            "valid_from": date(1991, 7, 4),
            "valid_to": None,
            "articles": [
                (
                    "Art. 23",
                    "Derecho de petición",
                    "Toda persona tiene derecho a presentar peticiones respetuosas a las autoridades por motivos de interés general o particular y a obtener pronta resolución.",
                ),
                (
                    "Art. 86",
                    "Acción de tutela",
                    "Toda persona tendrá acción de tutela para reclamar ante los jueces, en todo momento y lugar, la protección inmediata de sus derechos constitucionales fundamentales cuando quiera que éstos resulten vulnerados o amenazados.",
                ),
            ],
        },
        {
            "source": src_senado,
            "doc_kind": "LEY",
            "specialty": "CONSTITUCIONAL_PETICION",
            "norm_number": "1755",
            "norm_year": 2015,
            "title": "Ley 1755 de 2015 - Regulación del Derecho Fundamental de Petición",
            "issuing_entity": "Congreso de la República",
            "official_url": "https://www.suin-juriscol.gov.co/viewDocument.asp?id=30019937",
            "current_status": "VIGENTE",
            "version_label": "Texto original 2015",
            "valid_from": date(2015, 6, 30),
            "valid_to": None,
            "articles": [
                (
                    "Art. 14",
                    "Términos para resolver las distintas modalidades de peticiones",
                    "Salvo norma legal especial y so pena de sanción disciplinaria, toda petición deberá resolverse dentro de los quince (15) días siguientes a su recepción. Las peticiones de documentos y de información deberán resolverse dentro de los diez (10) días siguientes a su recepción. Las peticiones mediante las cuales se eleva una consulta a las autoridades en relación con las materias a su cargo deberán resolverse dentro de los treinta (30) días siguientes a su recepción.",
                ),
            ],
        },
        {
            "source": src_suin,
            "doc_kind": "DECRETO",
            "specialty": "CONSTITUCIONAL_PETICION",
            "norm_number": "2591",
            "norm_year": 1991,
            "title": "Decreto 2591 de 1991 - Reglamentación de la Acción de Tutela",
            "issuing_entity": "Presidencia de la República",
            "official_url": "https://www.suin-juriscol.gov.co/viewDocument.asp?id=1470244",
            "current_status": "VIGENTE",
            "version_label": "Texto vigente 1991",
            "valid_from": date(1991, 11, 19),
            "valid_to": None,
            "articles": [
                (
                    "Art. 29",
                    "Contenido y término del fallo de tutela",
                    "Dentro de los diez (10) días siguientes a la presentación de la solicitud el juez dictará fallo.",
                ),
            ],
        },
        {
            "source": src_suin,
            "doc_kind": "DECRETO",
            "specialty": "CONSTITUCIONAL_PETICION",
            "norm_number": "01",
            "norm_year": 1984,
            "title": "Decreto 01 de 1984 - Código Contencioso Administrativo (Derogado)",
            "issuing_entity": "Presidencia de la República",
            "official_url": "https://www.suin-juriscol.gov.co/viewDocument.asp?id=1000682",
            "current_status": "DEROGADA",
            "version_label": "Derogado por Ley 1437 de 2011",
            "valid_from": date(1984, 3, 1),
            "valid_to": date(2012, 7, 1),
            "articles": [
                (
                    "Art. 6",
                    "Término para resolver peticiones (derogado)",
                    "Las peticiones se resolverán o contestarán dentro de los quince (15) días siguientes a la fecha de su recibo. Norma derogada por la Ley 1437 de 2011.",
                ),
            ],
        },
        {
            "source": src_suin,
            "doc_kind": "DECRETO",
            "specialty": "LABORAL",
            "norm_number": "2663",
            "norm_year": 1950,
            "title": "Código Sustantivo del Trabajo (Decreto Ley 2663 de 1950)",
            "issuing_entity": "Presidencia de la República",
            "official_url": "https://www.suin-juriscol.gov.co/viewDocument.asp?id=1873664",
            "current_status": "VIGENTE",
            "version_label": "Texto compilado vigente",
            "valid_from": date(1951, 1, 1),
            "valid_to": None,
            "articles": [
                (
                    "Art. 488",
                    "Regla general de prescripción laboral",
                    "Las acciones correspondientes a los derechos regulados en este código prescriben en tres (3) años, que se cuentan desde que la respectiva obligación se haya hecho exigible, salvo en los casos de prescripciones especiales establecidas en el Código Procesal del Trabajo.",
                ),
                (
                    "Art. 489",
                    "Interrupción de la prescripción",
                    "El simple reclamo escrito del trabajador, recibido por el empleador, acerca de un derecho debidamente determinado, interrumpe la prescripción por una sola vez, la cual principia a contarse de nuevo a partir del reclamo y por un lapso igual al señalado para la prescripción correspondiente.",
                ),
            ],
        },
        {
            "source": src_senado,
            "doc_kind": "LEY",
            "specialty": "CONSUMIDOR",
            "norm_number": "1480",
            "norm_year": 2011,
            "title": "Ley 1480 de 2011 - Estatuto del Consumidor",
            "issuing_entity": "Congreso de la República",
            "official_url": "https://www.suin-juriscol.gov.co/viewDocument.asp?id=1681834",
            "current_status": "VIGENTE",
            "version_label": "Texto vigente 2011",
            "valid_from": date(2012, 4, 12),
            "valid_to": None,
            "articles": [
                (
                    "Art. 47",
                    "Derecho de retracto",
                    "En todos los contratos para la venta de bienes y prestación de servicios mediante sistemas de financiación otorgada por el productor o proveedor, venta de tiempos compartidos o ventas que utilizan métodos no tradicionales o a distancia, se entenderá pactado el derecho de retracto por parte del consumidor. El término máximo para ejercer el derecho de retracto será de cinco (5) días hábiles contados a partir de la entrega del bien o de la celebración del contrato en caso de la prestación de servicios.",
                ),
                (
                    "Art. 58",
                    "Procedimiento de protección al consumidor y reclamación directa",
                    "Para la reclamación directa previa ante el productor o proveedor, este deberá dar respuesta dentro de los quince (15) días hábiles siguientes a la recepción de la reclamación.",
                ),
            ],
        },
        {
            "source": src_senado,
            "doc_kind": "LEY",
            "specialty": "TRANSITO",
            "norm_number": "769",
            "norm_year": 2002,
            "title": "Ley 769 de 2002 - Código Nacional de Tránsito Terrestre",
            "issuing_entity": "Congreso de la República",
            "official_url": "https://www.suin-juriscol.gov.co/viewDocument.asp?id=1667978",
            "current_status": "VIGENTE",
            "version_label": "Texto vigente con modificaciones",
            "valid_from": date(2002, 11, 8),
            "valid_to": None,
            "articles": [
                (
                    "Art. 136",
                    "Reducción de la multa y comparecencia",
                    "Una vez surtida la orden de comparendo, si el inculpado acepta la comisión de la infracción, podrá cancelar el cincuenta por ciento (50%) del valor de la multa dentro de los cinco (5) días siguientes a la orden de comparendo (en vía) realizando el curso pedagógico, o comparecer en audiencia pública para rechazarla e impugnarla.",
                ),
            ],
        },
        {
            "source": src_senado,
            "doc_kind": "LEY",
            "specialty": "TRANSITO",
            "norm_number": "1801",
            "norm_year": 2016,
            "title": "Ley 1801 de 2016 - Código Nacional de Seguridad y Convivencia Ciudadana",
            "issuing_entity": "Congreso de la República",
            "official_url": "https://www.suin-juriscol.gov.co/viewDocument.asp?id=30021736",
            "current_status": "VIGENTE",
            "version_label": "Texto vigente 2016",
            "valid_from": date(2017, 1, 30),
            "valid_to": None,
            "articles": [
                (
                    "Art. 180",
                    "Multas y objeción de medidas correctivas",
                    "Si la persona no está de acuerdo con la aplicación de la multa señalada en la orden de comparendo o con el cumplimiento de la medida de participación en programa comunitario o actividad pedagógica de convivencia, podrá presentarse dentro de los tres (3) días hábiles siguientes ante la autoridad competente para objetar la medida mediante el procedimiento verbal abreviado.",
                ),
            ],
        },
    ]

    for item in corpus:
        doc = LegalDocument(
            source_id=item["source"].id,
            doc_kind=item["doc_kind"],
            specialty=item["specialty"],
            norm_number=item["norm_number"],
            norm_year=item["norm_year"],
            title=item["title"],
            issuing_entity=item["issuing_entity"],
            official_url=item["official_url"],
            current_status=item["current_status"],
        )
        db.add(doc)
        await db.flush()

        concat_text = "|".join(f"{num}:{body}" for num, _, body in item["articles"])
        ver = LegalVersion(
            document_id=doc.id,
            version_label=item["version_label"],
            valid_from=item["valid_from"],
            valid_to=item["valid_to"],
            source_url=item["official_url"],
            content_sha256=_sha256(concat_text),
            verification_status="VERIFICADA",
        )
        db.add(ver)
        await db.flush()

        for num, heading, body in item["articles"]:
            db.add(
                LegalArticle(
                    version_id=ver.id,
                    article_number=num,
                    heading=heading,
                    body_text=body,
                )
            )

    # Sentencia hito verificable de Corte Constitucional sobre Derecho de Petición (T-230 de 2020)
    sent_doc = LegalDocument(
        source_id=src_corte.id,
        doc_kind="SENTENCIA",
        specialty="CONSTITUCIONAL_PETICION",
        norm_number="T-230",
        norm_year=2020,
        title="Sentencia T-230 de 2020 - Corte Constitucional (Núcleo esencial del derecho de petición)",
        issuing_entity="Corte Constitucional",
        official_url="https://www.corteconstitucional.gov.co/relatoria/2020/T-230-20.htm",
        current_status="VIGENTE",
    )
    db.add(sent_doc)
    await db.flush()

    db.add(
        JurisprudenceMetadata(
            document_id=sent_doc.id,
            corporation="Corte Constitucional",
            chamber="Sala Tercera de Revisión",
            case_docket="T-7.648.100",
            decision_date=date(2020, 7, 7),
            reporting_judge="Luis Guillermo Guerrero Pérez",
            legal_issue="Alcance del derecho de petición frente a particulares y elementos del núcleo esencial (pronta resolución y respuesta de fondo).",
            decision_summary="Reitera que la respuesta al derecho de petición debe ser oportuna, de fondo, clara, precisa y congruente, además de ser puesta en conocimiento del peticionario.",
            ratio_decidendi="El derecho de petición no implica una respuesta favorable, pero sí exige resolución de fondo, congruente con lo pedido y notificada oportunamente.",
            obiter_dicta="Consideraciones generales sobre canales electrónicos de radicación.",
            binding_force="INTER_PARTES",
        )
    )

    await db.commit()
