"""`GA-UAT-HATCHERY-S1` · `SPEC 021` E1 — filtro de etapa del historial, resuelto en la consulta.

La etapa es una cadena productiva y, en progenitoras y reproductoras, además la fase del lote en
la fecha del evento. Solo **estrecha**: reutiliza el predicado de unidad de la autorización y se
combina con el resto de filtros por `AND`, antes de contar y paginar.
"""
from sqlalchemy import and_, exists, or_, select

from ..business_units.classification import predicado_de_evento
from ..business_units.scope import lotes_alcanzables
from ..lots.models import LotPhase
from ..masters.models import Lot, ProductivePhase
from .models import OperationalEvent

#: etapa → (cadena, fase). `None`: la cadena no se divide por fase.
ETAPAS: dict[str, tuple[str, str | None]] = {
    "grandparent_rearing": ("grandparent", "cria"),
    "grandparent_production": ("grandparent", "produccion"),
    "breeder_rearing": ("breeder", "cria"),
    "breeder_production": ("breeder", "produccion"),
    "hatchery": ("hatchery", None),
    "broiler": ("broiler", None),
}
PATRON_DE_ETAPA = "^(" + "|".join(ETAPAS) + ")$"


def _en_produccion():
    """La misma lectura que `resolveStageKey` en la interfaz: sin fase de producción, es cría."""
    return exists(
        select(LotPhase.id)
        .join(ProductivePhase, ProductivePhase.id == LotPhase.phase_id)
        .where(
            LotPhase.lot_id == OperationalEvent.lot_id,
            LotPhase.start_date <= OperationalEvent.event_date,
            or_(LotPhase.end_date.is_(None), LotPhase.end_date >= OperationalEvent.event_date),
            or_(ProductivePhase.code == "PROD",
                *(ProductivePhase.name.ilike(f"%{t}%") for t in ("producc", "production", "huevo"))),
        )
    )


def predicado_de_etapa(etapa: str, unidades_de_alcance, company_id):
    cadena, fase = ETAPAS[etapa]
    unidades = [cadena] if cadena in unidades_de_alcance else []
    condiciones = [
        predicado_de_evento(unidades, company_id),
        # El lote manda: un evento con lote de otra cadena no entra por su clasificación.
        or_(OperationalEvent.lot_id.is_(None),
            OperationalEvent.lot_id.in_(lotes_alcanzables(company_id, unidades)),
            OperationalEvent.lot_id.in_(select(Lot.id).where(Lot.bird_type.is_(None)))),
    ]
    if fase == "produccion":
        condiciones.append(_en_produccion())
    elif fase == "cria":
        condiciones.append(~_en_produccion())
    return and_(*condiciones)
