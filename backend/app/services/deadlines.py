from dataclasses import dataclass
from datetime import date, timedelta


def _easter_sunday(year: int) -> date:
    """Algoritmo gregoriano anónimo para calcular el Domingo de Pascua."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def _next_monday(d: date) -> date:
    """Traslada un festivo al lunes siguiente según la Ley 51 de 1983 (Ley Emiliani)."""
    if d.weekday() == 0:
        return d
    return d + timedelta(days=(7 - d.weekday()))


def colombian_holidays(year: int) -> set[date]:
    """Retorna el conjunto de días festivos oficiales de la República de Colombia para un año."""
    fixed = {
        date(year, 1, 1),   # Año Nuevo
        date(year, 5, 1),   # Día del Trabajo
        date(year, 7, 20),  # Independencia
        date(year, 8, 7),   # Batalla de Boyacá
        date(year, 12, 8),  # Inmaculada Concepción
        date(year, 12, 25), # Navidad
    }
    emiliani = {
        _next_monday(date(year, 1, 6)),
        _next_monday(date(year, 3, 19)),
        _next_monday(date(year, 6, 29)),
        _next_monday(date(year, 8, 15)),
        _next_monday(date(year, 10, 12)),
        _next_monday(date(year, 11, 1)),
        _next_monday(date(year, 11, 11)),
    }
    easter = _easter_sunday(year)
    easter_holidays = {
        easter - timedelta(days=3),  # Jueves Santo
        easter - timedelta(days=2),  # Viernes Santo
        _next_monday(easter + timedelta(days=39)),  # Ascensión
        _next_monday(easter + timedelta(days=60)),  # Corpus Christi
        _next_monday(easter + timedelta(days=68)),  # Sagrado Corazón
    }
    return fixed | emiliani | easter_holidays


def is_colombian_business_day(d: date) -> bool:
    """Verifica si una fecha es día hábil en Colombia (lunes a viernes, no festivo)."""
    if d.weekday() >= 5:
        return False
    return d not in colombian_holidays(d.year)


def add_business_days(start: date, days: int) -> date:
    """Suma días hábiles colombianos a partir del día siguiente al hecho activador."""
    current = start
    counted = 0
    while counted < days:
        current += timedelta(days=1)
        if is_colombian_business_day(current):
            counted += 1
    return current


@dataclass(frozen=True)
class DeadlineRule:
    code: str
    specialty: str
    norm_reference: str
    trigger_event: str
    unit: str  # BUSINESS_DAYS | CALENDAR_YEARS
    amount: int
    assumptions: str


RULES_CATALOG: dict[str, DeadlineRule] = {
    "PET_GENERAL_15D": DeadlineRule(
        code="PET_GENERAL_15D",
        specialty="CONSTITUCIONAL_PETICION",
        norm_reference="Ley 1755 de 2015, Art. 14",
        trigger_event="Recepción de petición de interés general o particular",
        unit="BUSINESS_DAYS",
        amount=15,
        assumptions="Cómputo en días hábiles colombianos sin suspensiones especiales ni términos diferenciales.",
    ),
    "PET_DOCS_10D": DeadlineRule(
        code="PET_DOCS_10D",
        specialty="CONSTITUCIONAL_PETICION",
        norm_reference="Ley 1755 de 2015, Art. 14 num. 1",
        trigger_event="Recepción de petición de documentos o información",
        unit="BUSINESS_DAYS",
        amount=10,
        assumptions="Cómputo en días hábiles colombianos.",
    ),
    "PET_CONSULTA_30D": DeadlineRule(
        code="PET_CONSULTA_30D",
        specialty="CONSTITUCIONAL_PETICION",
        norm_reference="Ley 1755 de 2015, Art. 14 num. 2",
        trigger_event="Recepción de consulta jurídica/técnica ante autoridad",
        unit="BUSINESS_DAYS",
        amount=30,
        assumptions="Cómputo en días hábiles colombianos.",
    ),
    "TUTELA_FALLO_10D": DeadlineRule(
        code="TUTELA_FALLO_10D",
        specialty="CONSTITUCIONAL_PETICION",
        norm_reference="Decreto 2591 de 1991, Art. 29",
        trigger_event="Presentación de solicitud de acción de tutela",
        unit="BUSINESS_DAYS",
        amount=10,
        assumptions="Cómputo en días hábiles judiciales sin vacancia ni suspensiones.",
    ),
    "CONS_RETRACTO_5D": DeadlineRule(
        code="CONS_RETRACTO_5D",
        specialty="CONSUMIDOR",
        norm_reference="Ley 1480 de 2011, Art. 47",
        trigger_event="Entrega del bien o celebración del contrato de prestación de servicios",
        unit="BUSINESS_DAYS",
        amount=5,
        assumptions="Aplica a ventas a distancia, no tradicionales o financiadas directamente.",
    ),
    "CONS_RECLAMO_15D": DeadlineRule(
        code="CONS_RECLAMO_15D",
        specialty="CONSUMIDOR",
        norm_reference="Ley 1480 de 2011, Art. 58 num. 5 lit. b",
        trigger_event="Recepción de reclamación directa por el productor o proveedor",
        unit="BUSINESS_DAYS",
        amount=15,
        assumptions="Cómputo en días hábiles colombianos.",
    ),
    "LAB_PRESCRIPCION_3A": DeadlineRule(
        code="LAB_PRESCRIPCION_3A",
        specialty="LABORAL",
        norm_reference="Código Sustantivo del Trabajo, Art. 488",
        trigger_event="Exigibilidad de la obligación laboral",
        unit="CALENDAR_YEARS",
        amount=3,
        assumptions="No contempla interrupción por reclamo escrito (Art. 489 CST) ni suspensiones judiciales.",
    ),
    "TRANS_IMPUGNACION_5D": DeadlineRule(
        code="TRANS_IMPUGNACION_5D",
        specialty="TRANSITO",
        norm_reference="Ley 769 de 2002, Art. 136",
        trigger_event="Notificación de orden de comparendo en vía",
        unit="BUSINESS_DAYS",
        amount=5,
        assumptions="Plazo para comparecencia / descuento del 50% con curso pedagógico.",
    ),
}


def calculate_deadline(
    rule_code: str,
    start_date: date | None,
    has_unverified_suspensions: bool = False,
) -> dict[str, object]:
    """Calcula determinísticamente un vencimiento jurídico o rechaza emitir fecha si faltan datos."""
    rule = RULES_CATALOG.get(rule_code)
    if not rule:
        raise ValueError(f"Regla de término desconocida: {rule_code}")

    if start_date is None or has_unverified_suspensions:
        missing = []
        if start_date is None:
            missing.append("Fecha inicial exacta del hecho activador")
        if has_unverified_suspensions:
            missing.append("Detalle de suspensiones o interrupciones aplicables")
        return {
            "status": "INCOMPLETO",
            "rule_code": rule.code,
            "norm_reference": rule.norm_reference,
            "trigger_event": rule.trigger_event,
            "calculated_due_date": None,
            "missing_data": missing,
            "verification_status": "REQUIERE_DATOS",
            "assumptions": rule.assumptions,
        }

    if rule.unit == "BUSINESS_DAYS":
        due = add_business_days(start_date, rule.amount)
    else:
        try:
            due = start_date.replace(year=start_date.year + rule.amount)
        except ValueError:
            # Manejo de 29 de febrero en año bisiesto
            due = start_date.replace(year=start_date.year + rule.amount, month=2, day=28)
        while not is_colombian_business_day(due):
            due += timedelta(days=1)

    return {
        "status": "CALCULADO",
        "rule_code": rule.code,
        "specialty": rule.specialty,
        "norm_reference": rule.norm_reference,
        "trigger_event": rule.trigger_event,
        "start_date": start_date.isoformat(),
        "unit": rule.unit,
        "amount": rule.amount,
        "calculated_due_date": due.isoformat(),
        "assumptions": rule.assumptions,
        "verification_status": "DETERMINISTA_VERIFICADO",
    }
