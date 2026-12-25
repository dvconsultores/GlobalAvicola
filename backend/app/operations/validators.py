"""
Business rules validators for operational events.
BR-01 through BR-19 from the spec.
"""
import math
from datetime import date
from typing import Optional

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import BirdMovement, EggMovement, EventStatus, EventType, HatcheryParams, OperationalEvent


class BusinessRuleViolation(Exception):
    """Raised when a business rule is violated."""
    def __init__(self, message: str, rule_id: str = ""):
        self.message = message
        self.rule_id = rule_id
        super().__init__(message)


# ─── Balance helpers ──────────────────────────────────────────────────────────

async def _suma_neta(db: AsyncSession, lot_id: int, columna, columna_evento, tipos,
                     sexo: str | None = None) -> int:
    """Σ natural de los eventos del lote de esos tipos, **menos** las contrapartidas efectivas.

    `GA-REM-041 §3.4` · `OD-19 §3, §5`. El original revertido sigue sumando en su signo (la
    historia dice que ocurrió); su contrapartida —mismo tipo, mismas cantidades— resta
    exactamente lo mismo cuando es **efectiva** (`REVERSED`). Una contrapartida pendiente,
    rechazada o cancelada no cuenta: ni suma como movimiento (no lo es) ni resta todavía.
    No hay exclusión retroactiva: las dos filas están y las dos suman.
    """
    from .models import Reversal

    contrapartidas = select(Reversal.reversal_event_id).where(Reversal.reversal_event_id.is_not(None))
    base = (
        select(func.coalesce(func.sum(columna), 0))
        .join(OperationalEvent, columna_evento == OperationalEvent.id)
        .where(OperationalEvent.lot_id == lot_id, OperationalEvent.event_type.in_(list(tipos)))
    )
    if sexo is not None:  # `R-191`: saldo por sexo (misma semántica de contrapartidas)
        base = base.where(BirdMovement.sex == sexo)
    natural = (await db.execute(base.where(
        OperationalEvent.status.not_in([EventStatus.CANCELLED]),
        OperationalEvent.id.not_in(contrapartidas),
    ))).scalar() or 0
    efectivas = (await db.execute(base.where(
        OperationalEvent.status == EventStatus.REVERSED,
        OperationalEvent.id.in_(contrapartidas),
    ))).scalar() or 0
    return int(natural) - int(efectivas)


async def get_current_bird_balance(db: AsyncSession, lot_id: int) -> int:
    """Saldo vivo de aves del lote.

        SALDO = saldo de apertura + Σ(entradas) − Σ(salidas)

        Apertura : `initial_male_count` + `initial_female_count` del `OpeningBalance`
        Entradas : BIRD_RECEPTION, BIRTH_REGISTRATION
        Salidas  : MORTALITY_RECORDING, CULL_RECORDING, BIRD_EXIT, CHICK_DISPATCH
        Neutros  : BIRD_TRANSFER, BIRD_DISTRIBUTION  (intra-lote, `RR-02`)

    El saldo de apertura es `R-67`. Sin él, un lote incorporado con
    `POST /lots/activate-manual` tenía saldo 0 y `BR-01` rechazaba toda mortalidad,
    descarte y salida: quedaba inoperable. Y ese es justamente el mecanismo previsto para
    incorporar lotes ya en marcha cuando el sistema se instala en un cliente
    (`docs/02 §3.9`, prioridad «Crítica (para implantación)»).

    Los campos `accumulated_mortality_*` y `accumulated_culls_*` **no se restan**: son
    histórico previo a la implantación, capturado para continuidad de indicadores.
    Restarlos sería el doble conteo que `docs/02 §3.9.2` prohíbe. Resuelto como `RC-08`
    por evidencia de nivel 3, regla `RR-08` (`GA-REM-005`, enmienda `R-67`).
    """
    in_types = [EventType.BIRD_RECEPTION, EventType.BIRTH_REGISTRATION]
    out_types = [
        EventType.MORTALITY_RECORDING,
        EventType.CULL_RECORDING,
        EventType.BIRD_EXIT,
        EventType.CHICK_DISPATCH,
    ]
    entradas = await _suma_neta(db, lot_id, BirdMovement.quantity, BirdMovement.event_id, in_types)
    salidas = await _suma_neta(db, lot_id, BirdMovement.quantity, BirdMovement.event_id, out_types)
    from ..lots.models import OpeningBalance

    # SPEC 006: la población mixta de apertura (engorde; pollitos en incubadora) también es saldo.
    apertura = await db.execute(
        select(
            func.coalesce(OpeningBalance.initial_male_count, 0)
            + func.coalesce(OpeningBalance.initial_female_count, 0)
            + func.coalesce(OpeningBalance.initial_mixed_count, 0)
        ).where(OpeningBalance.lot_id == lot_id)
    )

    return (apertura.scalar() or 0) + entradas - salidas


async def get_current_bird_balance_by_sex(db: AsyncSession, lot_id: int) -> tuple[int, int]:
    """Saldo vivo por sexo `(machos, hembras)` — `R-191` (poblaciones de una transición).

    Misma taxonomía, contrapartidas y apertura que `get_current_bird_balance`. Las filas
    `mixed` no se reparten (no se inventa): solo cuenta cada sexo declarado; un lote con
    filas mixtas sigue teniendo su saldo total en el helper original.
    """
    in_types = [EventType.BIRD_RECEPTION, EventType.BIRTH_REGISTRATION]
    out_types = [
        EventType.MORTALITY_RECORDING,
        EventType.CULL_RECORDING,
        EventType.BIRD_EXIT,
        EventType.CHICK_DISPATCH,
    ]
    from ..lots.models import OpeningBalance

    saldos = []
    for sexo in ("male", "female"):
        entradas = await _suma_neta(db, lot_id, BirdMovement.quantity,
                                    BirdMovement.event_id, in_types, sexo=sexo)
        salidas = await _suma_neta(db, lot_id, BirdMovement.quantity,
                                   BirdMovement.event_id, out_types, sexo=sexo)
        apertura = (await db.execute(
            select(func.coalesce(
                OpeningBalance.initial_male_count if sexo == "male" else OpeningBalance.initial_female_count,
                0,
            )).where(OpeningBalance.lot_id == lot_id)
        )).scalar() or 0
        saldos.append((apertura or 0) + entradas - salidas)
    return int(saldos[0]), int(saldos[1])


TIPO_DISPONIBLE = "fertile"


def cuenta_como_disponible(egg_type: str | None) -> bool:
    """`GA-REM-005-F` / `R-172` / `RR-17`: solo el huevo **fértil** es disponibilidad.

    Lo que se traslada a la incubadora es huevo fértil (`Bases` p.7-8 «Traslado de huevos
    fértiles»; p.9 «Número de Huevos Recibidos: cantidad de huevos fértiles recibidos»;
    `docs/02 §3.6.4/§3.7.1`; `spec.md :166/:187`). Sucios, rotos, infértiles, descartados y
    comerciales son hechos capturados —producción, roturas, indicadores— y no cuentan para
    despachar (`BR-02`) ni para cargar (`BR-03`): `CAPTURADO ≠ DISPONIBLE`. Un solo predicado,
    en un solo sitio, para los dos saldos; los dos saldos siguen siendo distintos.
    """
    return egg_type == TIPO_DISPONIBLE


def validate_egg_dispatch_types(egg_types) -> None:
    """`GA-REM-005-F` `AC-R172-04`: el despacho a incubadora solo lleva huevo fértil."""
    ajenos = sorted({t for t in egg_types if not cuenta_como_disponible(t)})
    if ajenos:
        raise BusinessRuleViolation(
            f"El despacho a incubadora es de huevo fértil; tipo(s) no despachable(s): {', '.join(str(t) for t in ajenos)}",
            "BR-02",
        )


async def get_egg_balance(db: AsyncSession, lot_id: int) -> int:
    """
    Fertile eggs available at the farm for dispatch.
    IN:  EGG_COLLECTION   (solo filas que cuentan como disponibles: `cuenta_como_disponible`)
    OUT: EGG_DISPATCH     (ídem; las filas históricas de otro tipo nunca fueron disponibilidad)

    `GA-REM-005-F` / `R-172`: hasta esta enmienda sumaba todas las `egg_type` y una recolección
    de 100 fértiles + 60 de otros tipos admitía despachar 160.
    """
    res_in = await db.execute(
        select(func.coalesce(func.sum(EggMovement.quantity), 0))
        .join(OperationalEvent, EggMovement.event_id == OperationalEvent.id)
        .where(
            OperationalEvent.lot_id == lot_id,
            OperationalEvent.event_type == EventType.EGG_COLLECTION,
            EggMovement.egg_type == TIPO_DISPONIBLE,
            OperationalEvent.status.not_in([EventStatus.CANCELLED]),
        )
    )
    res_out = await db.execute(
        select(func.coalesce(func.sum(EggMovement.quantity), 0))
        .join(OperationalEvent, EggMovement.event_id == OperationalEvent.id)
        .where(
            OperationalEvent.lot_id == lot_id,
            OperationalEvent.event_type == EventType.EGG_DISPATCH,
            EggMovement.egg_type == TIPO_DISPONIBLE,
            OperationalEvent.status.not_in([EventStatus.CANCELLED]),
        )
    )
    return (res_in.scalar() or 0) - (res_out.scalar() or 0)


async def get_hatchery_egg_balance(db: AsyncSession, lot_id: int) -> Optional[int]:
    """
    Eggs available at hatchery (received - loaded into incubators).
    IN:  EGG_RECEPTION_HATCHERY  (solo el fértil recibido: `Bases` p.9, `GA-REM-005-F`; las demás filas
                                  —diferencias vs enviado— se capturan y no cuentan)
    OUT: INCUBATION_LOAD (quantity_loaded from hatchery_params)

    Apertura migrada (SPEC 018 §10): saldo **exacto** de `saldo_apertura_por_cargar` (V4: recibidos −
    cargados − no incubables − fosa con los seis KNOWN). Si la apertura tiene un componente UNKNOWN el
    saldo del lote es UNKNOWN (`None`): BR-03 no autoriza cargas hasta corregir la carga inicial.
    """
    res_in = await db.execute(
        select(func.coalesce(func.sum(EggMovement.quantity), 0))
        .join(OperationalEvent, EggMovement.event_id == OperationalEvent.id)
        .where(
            OperationalEvent.lot_id == lot_id,
            OperationalEvent.event_type == EventType.EGG_RECEPTION_HATCHERY,
            EggMovement.egg_type == TIPO_DISPONIBLE,
            OperationalEvent.status.not_in([EventStatus.CANCELLED]),
        )
    )
    res_out = await db.execute(
        select(func.coalesce(func.sum(HatcheryParams.quantity_loaded), 0))
        .join(OperationalEvent, HatcheryParams.event_id == OperationalEvent.id)
        .where(
            OperationalEvent.lot_id == lot_id,
            OperationalEvent.event_type == EventType.INCUBATION_LOAD,
            OperationalEvent.status.not_in([EventStatus.CANCELLED]),
        )
    )
    # SPEC 006: un proceso de incubación migrado abre con huevo recibido y aún no cargado; sin esa
    # apertura el lote nacía con saldo 0 y `BR-03` rechazaba la primera carga posterior al corte.
    # SPEC 018 §10 (BR-03 UNKNOWN FAIL-SAFE): la apertura sale de la función canónica compartida con
    # el preview y la reconciliación. Un componente pre-carga UNKNOWN NO se omite: la suma conocida es
    # una cota superior, no un saldo demostrado ⇒ el saldo es UNKNOWN y no autoriza consumo.
    from ..cutover.saldo_incubadora import saldo_apertura_del_lote

    _, apertura = await saldo_apertura_del_lote(db, lot_id)
    if apertura is None:
        return None
    return int(apertura) + (res_in.scalar() or 0) - (res_out.scalar() or 0)


async def get_viable_chick_balance(db: AsyncSession, lot_id: int) -> int:
    """
    Viable chicks available for dispatch.
    IN:  BIRTH_REGISTRATION (bird_movements)
    OUT: CHICK_DISPATCH · MORTALITY_RECORDING · CULL_RECORDING (bird_movements)

    `GA-REM-005-B` / `R-130`: «viable» descontaba solo lo despachado, de modo que un lote con
    100 nacidos, 10 muertos y 5 descartados admitía despachar 100 y dejaba el saldo de aves en
    −15 pese a `BR-04`. Viable = nacidos − muertos − descartados − ya despachados, que es lo que
    «viable» significa (`Bases` p.9: sanos frente a débiles) y coincide con el saldo del lote.
    """
    nacidos = await _suma_neta(db, lot_id, BirdMovement.quantity, BirdMovement.event_id, [EventType.BIRTH_REGISTRATION])
    salidas = await _suma_neta(db, lot_id, BirdMovement.quantity, BirdMovement.event_id,
                               [EventType.CHICK_DISPATCH, EventType.MORTALITY_RECORDING, EventType.CULL_RECORDING])
    # SPEC 006: pollitos ya nacidos y aún en planta al corte (`opening_balances.initial_mixed_count`
    # de un lote con apertura de incubadora) son viables para despachar.
    from ..cutover.models import HatcheryOpening
    from ..lots.models import OpeningBalance

    apertura = (await db.execute(
        select(func.coalesce(OpeningBalance.initial_mixed_count, 0))
        .join(HatcheryOpening, HatcheryOpening.opening_id == OpeningBalance.id)
        .where(OpeningBalance.lot_id == lot_id)
    )).scalar() or 0
    return int(apertura) + nacidos - salidas


# ─── Business rule validators ─────────────────────────────────────────────────

async def bloquear_saldo_del_lote(db: AsyncSession, lot_id: int) -> None:
    """`GA-REM-005-B` / `R-130` `AC-R130-10`: serializa los decrementos de un mismo lote.

    El saldo se calcula leyendo eventos y la sesión es por petición (`READ COMMITTED`): dos
    decrementos concurrentes leían el mismo saldo y se aprobaban ambos. `SELECT … FOR UPDATE`
    sobre la fila del lote hace que el segundo espere a que el primero confirme y lea el
    saldo ya reducido. El bloqueo vive lo que la transacción de la petición
    (`RutaTransaccional`) y solo toca la fila de **ese** lote: sin cadena de bloqueos, sin
    interbloqueo posible.
    """
    from ..masters.models import Lot
    await db.execute(select(Lot.id).where(Lot.id == lot_id).with_for_update())


async def validate_bird_decrement(
    db: AsyncSession, lot_id: int, quantity: int, etiqueta: str
) -> None:
    """`BR-01` para toda salida humana del saldo de aves: mortalidad, descarte y salida.

    `GA-REM-005 E.3` enumera las cuatro salidas del saldo y hasta `R-130` solo la mortalidad
    se validaba contra él: un descarte o una salida a planta mayor que el saldo se registraba
    y `get_current_bird_balance` quedaba negativo. La regla es una sola, en un solo sitio:
    cantidad > 0 y cantidad ≤ saldo, leído bajo el bloqueo de la fila del lote.
    """
    if quantity <= 0:
        raise BusinessRuleViolation(
            f"La cantidad de {etiqueta} debe ser mayor a cero", "BR-01"
        )
    await bloquear_saldo_del_lote(db, lot_id)
    balance = await get_current_bird_balance(db, lot_id)
    if quantity > balance:
        raise BusinessRuleViolation(
            f"{etiqueta.capitalize()} ({quantity}) excede el saldo de aves disponibles ({balance})",
            "BR-01",
        )


async def validate_mortality(db: AsyncSession, lot_id: int, quantity: int) -> None:
    """BR-01: Mortality cannot exceed available bird balance."""
    await validate_bird_decrement(db, lot_id, quantity, "mortalidad")


async def validate_egg_dispatch(db: AsyncSession, lot_id: int, quantity: int) -> None:
    """BR-02: Egg dispatch cannot exceed available egg balance.

    `GA-REM-005-D` / `R-161`: el saldo se lee **bajo el bloqueo de la fila del lote**, como
    el de aves (`validate_bird_decrement`): dos despachos concurrentes leían el mismo saldo y
    ambos confirmaban. Bloquear antes de leer hace que el segundo espere y lea el saldo ya
    reducido. Cantidad > 0: el servicio ya no salta esta regla con cantidad 0.
    """
    if quantity <= 0:
        raise BusinessRuleViolation("La cantidad de huevos debe ser mayor a cero", "BR-02")
    await bloquear_saldo_del_lote(db, lot_id)
    balance = await get_egg_balance(db, lot_id)
    if quantity > balance:
        raise BusinessRuleViolation(
            f"Despacho de huevos ({quantity}) excede el saldo disponible ({balance}). "
            "Registre primero la recolección.",
            "BR-02",
        )


async def validate_incubation_load(db: AsyncSession, lot_id: int, quantity: int) -> None:
    """BR-03: Incubation load cannot exceed eggs received at hatchery.

    `GA-REM-005-D` / `R-161`: misma primitiva que `BR-02` — bloqueo de la fila del lote antes de
    leer los huevos disponibles en incubadora.
    """
    if quantity <= 0:
        raise BusinessRuleViolation("La cantidad a cargar debe ser mayor a cero", "BR-03")
    await bloquear_saldo_del_lote(db, lot_id)
    balance = await get_hatchery_egg_balance(db, lot_id)
    if balance is None:
        # SPEC 018 §10: sin saldo exacto (apertura con componentes UNKNOWN) no se autoriza ninguna carga.
        from ..cutover.saldo_incubadora import MENSAJE_SALDO_INCOMPLETO, REGLA_SALDO_INCOMPLETO

        raise BusinessRuleViolation(MENSAJE_SALDO_INCOMPLETO, REGLA_SALDO_INCOMPLETO)
    if quantity > balance:
        raise BusinessRuleViolation(
            f"Carga de incubadora ({quantity}) excede los huevos disponibles en incubadora ({balance}). "
            "Registre primero la recepción de huevos.",
            "BR-03",
        )


async def validate_chick_dispatch(db: AsyncSession, lot_id: int, quantity: int) -> None:
    """BR-04: Chick dispatch cannot exceed viable births."""
    if quantity <= 0:
        raise BusinessRuleViolation("La cantidad de pollitos debe ser mayor a cero", "BR-04")
    await bloquear_saldo_del_lote(db, lot_id)
    balance = await get_viable_chick_balance(db, lot_id)
    if quantity > balance:
        raise BusinessRuleViolation(
            f"Despacho de pollitos ({quantity}) excede los pollitos viables disponibles ({balance}). "
            "Registre primero el nacimiento.",
            "BR-04",
        )


# ─── `GA-REM-005-E` · `R-173` · mutaciones posteriores al alta ───────────────────────────
#
# Los cuatro saldos son agregados dinámicos por `lot_id` y `status ≠ CANCELLED`: cambiar el lote
# de un evento mueve su efecto entero y cancelar una entrada lo resta. El invariante `saldo ≥ 0`
# (`B.2`, `D.1.4`) gobierna esas dos mutaciones igual que al alta (`RR-18`).

ENTRADAS_DE_SALDO = frozenset({EventType.BIRD_RECEPTION, EventType.BIRTH_REGISTRATION,
                               EventType.EGG_COLLECTION, EventType.EGG_RECEPTION_HATCHERY})
SALIDAS_DE_SALDO = frozenset({EventType.MORTALITY_RECORDING, EventType.CULL_RECORDING, EventType.BIRD_EXIT,
                              EventType.CHICK_DISPATCH, EventType.EGG_DISPATCH, EventType.INCUBATION_LOAD})


def tiene_efecto_en_saldo(event_type) -> bool:
    return event_type in ENTRADAS_DE_SALDO or event_type in SALIDAS_DE_SALDO


def efecto_persistido(event) -> int:
    """`n` del evento, derivado de sus filas persistidas; el cliente nunca lo aporta (`§E.2.5`)."""
    if event.event_type == EventType.INCUBATION_LOAD:
        return sum(hp.quantity_loaded or 0 for hp in event.hatchery_params)
    if event.event_type in (EventType.EGG_COLLECTION, EventType.EGG_DISPATCH, EventType.EGG_RECEPTION_HATCHERY):
        return sum(em.quantity for em in event.egg_movements if cuenta_como_disponible(em.egg_type))
    return sum(bm.quantity for bm in event.bird_movements)


async def bloquear_saldos_de_lotes(db: AsyncSession, *lot_ids) -> None:
    """Las filas de los lotes implicados, en orden ascendente de clave primaria (`§E.2.11`).

    Una sola convención para todos los escritores: sin interbloqueo A→B/B→A. Los validadores
    del alta vuelven a bloquear el destino dentro de la misma transacción (reentrante).
    """
    for lot_id in sorted({lote for lote in lot_ids if lote is not None}):
        await bloquear_saldo_del_lote(db, lot_id)


async def validate_retiro_de_entrada(db: AsyncSession, event, n: int, motivo: str) -> None:
    """La entrada deja de contar en su lote (anulación o reasignación): el lote queda `≥ 0`.

    Se lee **bajo el bloqueo** ya tomado por quien llama. Familia por tipo de evento; para el
    nacimiento se comprueban viables (`BR-04`) y aves (`BR-01`).
    """
    lot_id = event.lot_id
    reglas = {
        EventType.BIRD_RECEPTION: [("aves", "BR-01", get_current_bird_balance)],
        EventType.BIRTH_REGISTRATION: [("pollitos viables", "BR-04", get_viable_chick_balance), ("aves", "BR-01", get_current_bird_balance)],
        EventType.EGG_COLLECTION: [("huevos", "BR-02", get_egg_balance)],
        EventType.EGG_RECEPTION_HATCHERY: [("huevos en incubadora", "BR-03", get_hatchery_egg_balance)],
    }
    for etiqueta, regla, saldo_de in reglas.get(event.event_type, []):
        saldo = await saldo_de(db, lot_id)
        if saldo is None:
            # SPEC 018 §10: con el saldo inicial UNKNOWN no se puede demostrar que el lote quede `≥ 0`.
            from ..cutover.saldo_incubadora import MENSAJE_SALDO_INCOMPLETO, REGLA_SALDO_INCOMPLETO

            raise BusinessRuleViolation(MENSAJE_SALDO_INCOMPLETO, REGLA_SALDO_INCOMPLETO)
        if saldo - n < 0:
            raise BusinessRuleViolation(
                f"{motivo} dejaría el saldo de {etiqueta} del lote en {saldo - n} (saldo {saldo}, entrada {n})", regla,
            )


async def validate_salida_en_destino(db: AsyncSession, event, n: int, lote_destino: int) -> None:
    """La salida reasignada se valida en el destino **como un alta** (`AC-W09`, `B.2`): mismo validador."""
    tipo = event.event_type
    if tipo == EventType.MORTALITY_RECORDING:
        await validate_mortality(db, lote_destino, n)
    elif tipo in (EventType.CULL_RECORDING, EventType.BIRD_EXIT):
        await validate_bird_decrement(db, lote_destino, n, "descarte" if tipo == EventType.CULL_RECORDING else "salida")
    elif tipo == EventType.CHICK_DISPATCH:
        await validate_chick_dispatch(db, lote_destino, n)
    elif tipo == EventType.EGG_DISPATCH:
        await validate_egg_dispatch(db, lote_destino, n)
    elif tipo == EventType.INCUBATION_LOAD:
        await validate_incubation_load(db, lote_destino, n)


async def validate_lot_closure(db: AsyncSession, lot_id: int) -> None:
    """
    BR-05: Lot closure requires at least one weight_recording AND one feed_registration.
    Without these, FCR and final weight cannot be computed.

    `R-192` · `OD-19 §3.3`: un pesaje o alimento con el par `REVERSED` **no está vigente**
    — su efecto neto es cero y no puede ser la base del FCR/peso final.
    """
    has_weight = await db.execute(
        select(OperationalEvent.id).where(
            OperationalEvent.lot_id == lot_id,
            OperationalEvent.event_type == EventType.WEIGHT_RECORDING,
            OperationalEvent.status.not_in([EventStatus.CANCELLED, EventStatus.REVERSED]),
        ).limit(1)
    )
    if not has_weight.scalar_one_or_none():
        raise BusinessRuleViolation(
            "No se puede cerrar el lote sin al menos un registro de pesaje (requerido para calcular FCR y peso final)",
            "BR-05",
        )
    has_feed = await db.execute(
        select(OperationalEvent.id).where(
            OperationalEvent.lot_id == lot_id,
            OperationalEvent.event_type == EventType.FEED_REGISTRATION,
            OperationalEvent.status.not_in([EventStatus.CANCELLED, EventStatus.REVERSED]),
        ).limit(1)
    )
    if not has_feed.scalar_one_or_none():
        raise BusinessRuleViolation(
            "No se puede cerrar el lote sin al menos un registro de consumo de alimento (requerido para calcular FCR)",
            "BR-05",
        )


#: `docs/12 §4`. Estados en los que un registro **ya fue aprobado**: la aprobación es el
#: séptimo del ciclo y todo lo posterior la presupone. `sap_error` entra aquí porque solo se
#: alcanza desde `sent_to_sap`, que solo se alcanza desde `consolidated`, que solo se alcanza
#: desde `approved`: un fallo de integración no vuelve el registro «sin aprobar».
#:
#: Se aparta del conjunto que usan los indicadores de `P-15` —que omite `sap_error`— y a
#: propósito: aquél cuenta eventos para mostrar; éste decide si algo está aprobado.
ESTADOS_APROBADOS = (
    EventStatus.APPROVED,
    EventStatus.CONSOLIDATED,
    EventStatus.SENT_TO_SAP,
    EventStatus.SAP_CONFIRMED,
    EventStatus.SAP_ERROR,
)


async def validate_lot_records_approved(
    db: AsyncSession, lot_id: int, company_id: int | None = None,
) -> None:
    """`docs/12 §6 R7`: un lote no puede cerrarse si tiene registros sin aprobar.

    `R-76`. La regla estaba escrita en la documentación del ciclo de revisión y no existía en
    el código: `close_lot` comprobaba que el lote estuviera activo y que `BR-05` se cumpliera,
    y nada más. Un lote podía cerrarse con todos sus eventos en `registered`.

    **Registro** es el `OperationalEvent` del lote: `docs/12 §4` se titula «Estados del
    registro operativo» y el documento entero trata de esa entidad. No se generaliza a otras
    tablas —correcciones y aprobaciones son artefactos del propio flujo, y los lotes de
    trazabilidad o las fases no tienen estado que aprobar—.

    **`cancelled` no cuenta**: un registro anulado no representa operación alguna, y es lo que
    excluyen los ocho saldos de este mismo fichero.

    **`reversed` cuenta como decidido** (`R-192` · `OD-19 §6`): el par original+contrapartida
    se decide por el motor de aprobación; `REVERSED` es terminal y no admite acción, luego
    bloquear por él dejaría el lote cerrable solo por intervención en datos.

    **`rejected` sí cuenta**: no está aprobado. Y no atrapa el lote, porque `docs/12 §4`
    muestra que no es terminal — el operador lo reenvía corregido.

    Es una regla distinta de `BR-05`, con la que solo comparte el momento de ejecución: aquélla
    pregunta si hay base para el resumen final; ésta, si todo está aprobado.
    """
    consulta = (
        select(OperationalEvent.status, func.count(OperationalEvent.id))
        .where(
            OperationalEvent.lot_id == lot_id,
            OperationalEvent.status.not_in(
                (*ESTADOS_APROBADOS, EventStatus.CANCELLED, EventStatus.REVERSED)
            ),
        )
        .group_by(OperationalEvent.status)
    )
    if company_id is not None:
        consulta = consulta.where(OperationalEvent.company_id == company_id)

    pendientes = (await db.execute(consulta)).all()
    if not pendientes:
        return

    # `R-192` · `C-07` (`OD-19 §6`): cuando lo vivo son **contrapartidas de reverso**, el
    # detalle lo dice: la acción posible no es «aprobar el registro» sino decidir el reverso.
    from .models import Reversal

    vivos = (*ESTADOS_APROBADOS, EventStatus.CANCELLED, EventStatus.REVERSED)
    cuenta_reversos = (
        select(func.count(OperationalEvent.id))
        .join(Reversal, Reversal.reversal_event_id == OperationalEvent.id)
        .where(OperationalEvent.lot_id == lot_id, OperationalEvent.status.not_in(vivos))
    )
    if company_id is not None:
        cuenta_reversos = cuenta_reversos.where(OperationalEvent.company_id == company_id)
    reversos_pendientes = (await db.execute(cuenta_reversos)).scalar() or 0

    total = sum(n for _, n in pendientes)
    detalle = ", ".join(f"{n} en «{estado.value}»" for estado, n in pendientes)
    aviso = ""
    if reversos_pendientes:
        aviso = (
            f" {reversos_pendientes} reverso pendiente de decisión."
            if reversos_pendientes == 1
            else f" {reversos_pendientes} reversos pendientes de decisión."
        )
    raise BusinessRuleViolation(
        f"No se puede cerrar el lote: {total} registro(s) sin aprobar ({detalle}).{aviso} "
        "Apruébelos o anúlelos antes de cerrar.",
        "R7",
    )


async def validate_sap_document_unique(
    db: AsyncSession,
    lot_id: int,
    event_type: EventType,
    sap_document_ref: str | None,
    exclude_event_id: int | None = None,
) -> None:
    """
    BR-10: SAP documents must not be duplicated for the same lot+event_type combination.
    Only applies to documents that reference SAP (purchase orders, dispatch orders, etc.).
    """
    if not sap_document_ref:
        return
    q = select(OperationalEvent.id).where(
        OperationalEvent.lot_id == lot_id,
        OperationalEvent.event_type == event_type,
        OperationalEvent.sap_document_ref == sap_document_ref,
        OperationalEvent.status.not_in([EventStatus.CANCELLED]),
    )
    if exclude_event_id:
        q = q.where(OperationalEvent.id != exclude_event_id)
    result = await db.execute(q.limit(1))
    if result.scalar_one_or_none():
        raise BusinessRuleViolation(
            f"El documento SAP '{sap_document_ref}' ya fue registrado para este lote. "
            "Los documentos SAP no pueden duplicarse.",
            "BR-10",
        )


async def validate_event_date(db: AsyncSession, lot_id: int, event_date) -> None:
    """BR-06: Event date cannot be before lot activation date. CUT-GL-02: no event on/before the cutover date."""
    from ..masters.models import Lot
    result = await db.execute(select(Lot).where(Lot.id == lot_id))
    lot = result.scalar_one_or_none()
    if lot and lot.start_date and event_date < lot.start_date.date() if hasattr(lot.start_date, 'date') else False:
        if lot.activation_type != "manual":
            raise BusinessRuleViolation(
                f"Fecha del evento ({event_date}) anterior a la activación del lote ({lot.start_date})",
                "BR-06",
            )
    await validate_cutover_date(db, lot_id, event_date)


async def validate_cutover_date(db: AsyncSession, lot_id: int, event_date) -> None:
    """`CUT-GL-02` (SPEC 006): los datos de la plantilla representan el estado HASTA el corte.

    Un lote con saldo de apertura por cutover (`opening_balances.cutover_datetime`) no admite
    eventos con fecha **igual o anterior** a la fecha civil del corte: ese periodo ya está
    resumido en el opening y volver a registrarlo sería el doble conteo que `docs/02 §3.9.2`
    prohíbe. Rechazo determinista, con la regla citada; la activación manual (sin corte) no
    se ve afectada.
    """
    from ..lots.models import OpeningBalance

    corte = (await db.execute(
        select(OpeningBalance.cutover_datetime).where(OpeningBalance.lot_id == lot_id)
    )).scalar_one_or_none()
    if corte is None:
        return
    fecha_corte = corte.date() if hasattr(corte, "date") else corte
    fecha_evento = event_date.date() if hasattr(event_date, "date") and not isinstance(event_date, date) else event_date
    if fecha_evento <= fecha_corte:
        raise BusinessRuleViolation(
            f"Fecha del evento ({fecha_evento}) igual o anterior al corte operacional ({fecha_corte}): "
            "ese periodo ya está contenido en el saldo de apertura del lote migrado.",
            "CUT-GL-02",
        )


async def validate_lot_active(db: AsyncSession, lot_id: int, company_id: int | None = None) -> None:
    """BR-07: Movements require active lot, and the lot must belong to the caller.

    `R-42`: la consulta no filtraba por compañía. Como `create_event` fija
    `company_id = self.company_id` —la de quien pide— y el `lot_id` no se comprobaba, un
    usuario de la empresa A podía **registrar operaciones contra un lote de la empresa
    B**. El evento quedaba archivado bajo A pero ligado a un lote de B, y como el saldo de
    aves se calcula por `lot_id` sin filtro de compañía, contaminaba los balances de B.

    No era una fuga de lectura sino una **escritura entre inquilinos**, que es peor: los
    filtros de listado protegían la consulta y nadie comprobaba la referencia.

    `company_id` es opcional para no romper a los llamadores que aún no lo aportan; cuando
    llega, un lote ajeno se comporta como inexistente, que es lo que debe parecerle a
    quien no tiene derecho a verlo.
    """
    from ..masters.models import Lot, LotStatus
    consulta = select(Lot).where(Lot.id == lot_id)
    if company_id is not None:
        consulta = consulta.where(Lot.company_id == company_id)
    result = await db.execute(consulta)
    lot = result.scalar_one_or_none()
    if not lot:
        raise BusinessRuleViolation("Lote no encontrado", "BR-07")
    if lot.status != LotStatus.ACTIVE:
        raise BusinessRuleViolation(
            f"El lote no está activo (estado: {lot.status.value}). No se pueden registrar movimientos.",
            "BR-07",
        )


#: `GA-REM-021-A` · `B05`: etapas del cliente que exigen el consumo de agua (`Bases` p.2, 4, 12).
UNIDADES_CON_CONSUMO_DE_AGUA = {"breeder", "broiler"}


def validate_reception_reconciliation(event_type, bird_type, received_total, dead_on_arrival, rejected_on_arrival, alojadas: int) -> None:
    """`GA-REM-021` enmienda B · `B01` · `RR-12` · `BR-20` (`Recomendación central §6`).

    Recepción de reproductoras: `recibidas == alojadas + muertas al arribo + rechazadas`, con los tres
    datos declarados explícitamente (la ausencia no es `0`) y sin tolerancia. Las **alojadas** las
    calcula el servidor (Σ `bird_movements.quantity`): nunca vienen del cuerpo. Engorde declara solo la
    mortalidad inicial (`spec.md §4.8`); ningún otro tipo de evento ni otra cadena lleva estos datos.
    """
    tipo = getattr(event_type, "value", event_type)
    cadena = getattr(bird_type, "value", bird_type)
    declarados = [n for n, v in (("received_total", received_total), ("dead_on_arrival", dead_on_arrival),
                                 ("rejected_on_arrival", rejected_on_arrival)) if v is not None]
    if tipo != EventType.BIRD_RECEPTION.value:
        if declarados:
            raise BusinessRuleViolation(
                f"{', '.join(declarados)} solo se registra en una recepción de aves", "BR-20")
        return
    if cadena == "breeder":
        faltan = [n for n, v in (("received_total", received_total), ("dead_on_arrival", dead_on_arrival),
                                 ("rejected_on_arrival", rejected_on_arrival)) if v is None]
        if faltan:
            raise BusinessRuleViolation(
                "La recepción de reproductoras declara recibidas, mortalidad al arribo y rechazo "
                f"(falta: {', '.join(faltan)})", "BR-20")
        suma = alojadas + dead_on_arrival + rejected_on_arrival
        if received_total != suma:
            raise BusinessRuleViolation(
                f"El cuadre de la recepción no cierra: recibidas {received_total} ≠ alojadas {alojadas} + "
                f"mortalidad al arribo {dead_on_arrival} + rechazo {rejected_on_arrival} = {suma}", "BR-20")
        return
    if cadena == "broiler":
        sobran = [n for n in declarados if n != "dead_on_arrival"]
        if sobran:
            raise BusinessRuleViolation(
                f"{', '.join(sobran)} solo se registra en la recepción de reproductoras (Rec. §6)", "BR-20")
        return
    if declarados:
        raise BusinessRuleViolation(
            f"{', '.join(declarados)} solo se registra en la recepción de reproductoras o de engorde", "BR-20")


def validate_birth_registration(event_type, bird_type, chicks_healthy, chicks_weak, filas) -> None:
    """`GA-REM-005` enmienda C (`R-170`, `RR-14`) + `GA-REM-021` enmienda C (`B13`, `RR-15`) · `BR-21`.

    Una sola contabilidad de nacimientos: los nacidos son Σ `quantity` de las filas, con una fila por
    sexo y `mixed` (sin sexar) excluyente con las filas sexadas; el total no se declara, se deriva.
    Sanos y débiles (`Bases` p.9) son atributos disjuntos de los nacidos: obligatorios y explícitos en
    el nacimiento de incubadora, `sanos + débiles ≤ nacidos`, y nunca un saldo. `filas` son pares
    `(sex, quantity)`; se aplica en el alta, la edición y la corrección.
    """
    tipo = getattr(event_type, "value", event_type)
    cadena = getattr(bird_type, "value", bird_type)
    declarados = [n for n, v in (("chicks_healthy", chicks_healthy), ("chicks_weak", chicks_weak)) if v is not None]
    if tipo != EventType.BIRTH_REGISTRATION.value:
        if declarados:
            raise BusinessRuleViolation(f"{', '.join(declarados)} solo se registra en un nacimiento", "BR-21")
        return
    sexos = [(s.value if hasattr(s, "value") else s) or "mixed" for s, _ in filas]
    nacidos = sum(int(q or 0) for _, q in filas)
    if nacidos < 1:
        raise BusinessRuleViolation("Un nacimiento declara al menos un pollito nacido", "BR-21")
    if len(sexos) != len(set(sexos)):
        raise BusinessRuleViolation(
            "Los nacidos se declaran con una sola fila por sexo (el total se deriva; no se repite como fila)", "BR-21")
    if "mixed" in sexos and len(sexos) > 1:
        raise BusinessRuleViolation(
            "Los nacidos sin sexar (mixed) no se combinan con filas sexadas: el total no es una fila más", "BR-21")
    if cadena != "hatchery":
        if declarados:
            raise BusinessRuleViolation(f"{', '.join(declarados)} solo se registra en la incubadora (Bases p.9)", "BR-21")
        return
    faltan = [n for n, v in (("chicks_healthy", chicks_healthy), ("chicks_weak", chicks_weak)) if v is None]
    if faltan:
        raise BusinessRuleViolation(
            f"El nacimiento declara los pollitos sanos y los débiles (falta: {', '.join(faltan)})", "BR-21")
    if chicks_healthy + chicks_weak > nacidos:
        raise BusinessRuleViolation(
            f"Sanos {chicks_healthy} + débiles {chicks_weak} = {chicks_healthy + chicks_weak} superan los nacidos {nacidos}", "BR-21")


CLASES_DE_ADJUNTO_DE_IMPORTACION = ("sanitary_document", "import_permit", "customs_document", "vaccination_certificate", "origin_certificate")
CLASES_DE_ADJUNTO = ("photo", "document", "signature", "audio") + CLASES_DE_ADJUNTO_DE_IMPORTACION


def _cadena(bird_type) -> str | None:
    return getattr(bird_type, "value", bird_type) if bird_type is not None else None


def validate_import_plan(event_type, bird_type, plan, filas, sap_document_ref, supplier_id) -> None:
    """`GA-REM-042` · `R-152` · `BR-22` · `RR-19`: el plan de importación de abuelas (`docs/02 §3.4.1`).

    Solo sobre un lote de Progenitoras (`spec.md §4.4`: `grandparent_import` es un evento exclusivo de esa
    unidad). El plan viaja en `extra_data["import_plan"]` con tipo (`PlanDeImportacion`) y sus identidades
    son exactas y sin tolerancia, como el cuadre de `RR-12`: `embarcada = recibida + mortalidad en traslado`,
    `recibida = Σ ♂/♀`, `llegada ≥ salida`, `fin de cuarentena ≥ llegada`. La OC y el proveedor se declaran.
    Comprada frente a embarcada **no** se regula (`OD-04`: entregas parciales). Es un evento documental: no
    puebla el lote ni acumula contra la OC (la población y `BR-18` siguen en `bird_reception`).
    """
    tipo = getattr(event_type, "value", event_type)
    if tipo != EventType.GRANDPARENT_IMPORT.value:
        return
    if _cadena(bird_type) != "grandparent":
        raise BusinessRuleViolation("La importación de abuelas solo se registra sobre un lote de Progenitoras", "BR-22")
    if not isinstance(plan, dict) or not plan:
        raise BusinessRuleViolation("El plan de importación es obligatorio (país, cantidades comprada, embarcada y recibida, mortalidad en traslado, fechas)", "BR-22")
    from pydantic import ValidationError

    from .schemas import PlanDeImportacion

    try:
        p = PlanDeImportacion.model_validate(plan)
    except ValidationError as exc:
        detalle = "; ".join(f"{'.'.join(str(x) for x in e['loc'])}: {e['msg']}" for e in exc.errors()[:6])
        raise BusinessRuleViolation(f"Plan de importación inválido: {detalle}", "BR-22") from None
    if not sap_document_ref:
        raise BusinessRuleViolation("La importación de abuelas declara la orden de compra SAP", "BR-22")
    if supplier_id is None:
        raise BusinessRuleViolation("La importación de abuelas declara el proveedor internacional", "BR-22")
    if not filas:
        raise BusinessRuleViolation("La importación de abuelas declara las aves recibidas por sexo (machos y hembras)", "BR-22")
    recibidas = sum(int(q or 0) for _, q in filas)
    if p.received_total != recibidas:
        raise BusinessRuleViolation(
            f"La cantidad recibida ({p.received_total}) no cuadra con las aves recibidas por sexo ({recibidas})", "BR-22")
    if p.shipped_total != p.received_total + p.transit_mortality:
        raise BusinessRuleViolation(
            f"La cantidad embarcada ({p.shipped_total}) no cuadra con recibida {p.received_total} + mortalidad en traslado "
            f"{p.transit_mortality} = {p.received_total + p.transit_mortality}", "BR-22")
    if p.arrival_date < p.departure_date:
        raise BusinessRuleViolation(f"La fecha de llegada ({p.arrival_date}) es anterior a la de salida ({p.departure_date})", "BR-22")
    if p.quarantine_end_date is not None and p.quarantine_end_date < p.arrival_date:
        raise BusinessRuleViolation(f"El fin de la cuarentena ({p.quarantine_end_date}) es anterior a la llegada ({p.arrival_date})", "BR-22")


def validate_water_consumption(event_type, water_liters, bird_type) -> None:
    """`GA-REM-021` enmienda A · `B05` · `RR-10` (litros) · `RR-11` (> 0).

    Un dato, un registro: `water_liters` solo viaja en `water_consumption`, es obligatorio allí,
    estrictamente positivo (la ausencia de dato es ausencia, nunca `0`) y solo se registra sobre
    lotes de Reproductoras o Engorde; Incubadora no lo pide y Progenitoras no es etapa del
    documento del cliente. Se aplica en el alta, la edición y la corrección.
    """
    tipo = getattr(event_type, "value", event_type)
    if tipo == EventType.WATER_CONSUMPTION.value:
        if water_liters is None:
            raise BusinessRuleViolation("Registre los litros de agua consumidos", "B05")
        if water_liters <= 0:
            raise BusinessRuleViolation("Los litros de agua deben ser mayores que cero", "RR-11")
        cadena = getattr(bird_type, "value", bird_type)
        if cadena not in UNIDADES_CON_CONSUMO_DE_AGUA:
            raise BusinessRuleViolation(
                "El consumo de agua solo se registra en lotes de Reproductoras y Engorde", "B05")
    elif water_liters is not None:
        raise BusinessRuleViolation("Los litros de agua solo se registran en un evento de consumo de agua", "B05")


def validate_contenido_minimo(event_type, vaccine_id=None, medication_id=None,
                              bird_movements=None, feed_movements=None) -> None:
    """`GA-UAT-BREEDER-CRIA-S1-2026-11-10` · `SPEC 015 §4.1` — `RR-20`..`RR-23`.

    El «no vacío» del registro: cada operación tiene un dato sin el cual el evento no dice
    nada y que hasta ahora se aceptaba ausente con un `201`.

    * `RR-20` · pesaje: al menos una fila de `bird_movements` con `avg_weight > 0`.
    * `RR-21` · vacunación: `vaccine_id` presente.
    * `RR-22` · medicación: `medication_id` presente.
    * `RR-23` · alimento: al menos una fila de `feed_movements` con `quantity_kg > 0`.

    Los mensajes son en español, orientados al campo y sin código interno: el identificador
    de la regla viaja solo en el segundo argumento de `BusinessRuleViolation`, que el
    manejador expone aparte. Las filas son iterables de objetos con atributo (nunca se
    reenvía un total del cliente). Se aplica en el alta, la edición y la corrección.
    """
    tipo = getattr(event_type, "value", event_type)
    if tipo == EventType.WEIGHT_RECORDING.value:
        pesos = [getattr(fila, "avg_weight", None) for fila in (bird_movements or [])]
        if not any((peso or 0) > 0 for peso in pesos):
            raise BusinessRuleViolation(
                "Registre el peso promedio de al menos un sexo (mayor a cero)", "RR-20")
    elif tipo == EventType.VACCINATION.value:
        if vaccine_id is None:
            raise BusinessRuleViolation("Seleccione la vacuna aplicada", "RR-21")
    elif tipo == EventType.MEDICATION.value:
        if medication_id is None:
            raise BusinessRuleViolation("Seleccione el medicamento aplicado", "RR-22")
    elif tipo == EventType.FEED_REGISTRATION.value:
        kilos = [getattr(fila, "quantity_kg", None) for fila in (feed_movements or [])]
        if not any((cantidad or 0) > 0 for cantidad in kilos):
            raise BusinessRuleViolation(
                "Registre la cantidad de alimento (kg) mayor a cero", "RR-23")
        # `GA-UAT-BREEDER-CRIA-S2` · `SPEC 020 §6` · `RR-33` (`OD-S2-07`): un consumo sin identificar el
        # alimento no es trazable. Toda fila con kilos debe nombrar su tipo de alimento.
        if any((getattr(fila, "quantity_kg", None) or 0) > 0 and getattr(fila, "feed_type_id", None) is None
               for fila in (feed_movements or [])):
            raise BusinessRuleViolation("Seleccione el tipo de alimento", "RR-33")


def validate_muestra(event_type, sample_size, received_total=None, dead_on_arrival=None, alojadas: int = 0) -> None:
    """`GA-UAT-BREEDER-CRIA-S2` · `SPEC 020 §3.1` — `RR-24` y `RR-25`.

    La muestra tomada es una porción física de las aves: si se declara, es un entero >= 1
    (vacío = ausente; 0 y negativos no describen una muestra) y, en la recepción, no puede
    superar la población recibida. Población = `received_total` si está declarado; si no,
    las alojadas (Σ `bird_movements.quantity`, calculadas por el servidor) más la mortalidad
    al arribo declarada. Igual o menor: permitido. En el pesaje solo rige el mínimo de 1.
    """
    if sample_size is None:
        return
    if sample_size < 1:
        raise BusinessRuleViolation("El tamaño de muestra debe ser mayor a cero", "RR-24")
    tipo = getattr(event_type, "value", event_type)
    if tipo == EventType.BIRD_RECEPTION.value:
        poblacion = received_total if received_total is not None else (alojadas or 0) + (dead_on_arrival or 0)
        if sample_size > poblacion:
            raise BusinessRuleViolation(
                f"La muestra tomada no puede superar las aves recibidas ({poblacion})", "RR-25")


def validate_cantidades_no_negativas(dosage_per_bird=None, treatment_days=None, chicks_healthy=None, chicks_weak=None) -> None:
    """`GA-UAT-BREEDER-CRIA-S2` · `SPEC 020 §3.1` — `RR-26`: dosis, días y pollitos no son negativos.

    Vacío/`None` = ausente (nunca se valida); `0` es un cero conocido y se permite.
    """
    for valor, mensaje in (
        (dosage_per_bird, "La dosis por ave no puede ser negativa"),
        (treatment_days, "Los días de tratamiento no pueden ser negativos"),
        (chicks_healthy, "Los pollitos sanos no pueden ser negativos"),
        (chicks_weak, "Los pollitos débiles no pueden ser negativos"),
    ):
        if valor is not None and valor < 0:
            raise BusinessRuleViolation(mensaje, "RR-26")


#: `GA-UAT-BREEDER-CRIA-S2` · `spec 020 §6` · `RR-31` / `RR-32`: los mensajes se leen en el
#: formulario, junto al dato; el identificador de la regla viaja solo en `BusinessRuleViolation`.
MENSAJE_LOTE_DE_VACUNA = "Ingrese el lote de la vacuna aplicada"
MENSAJE_CAUSA_DE_MORTALIDAD = (
    "Seleccione la causa de la mortalidad (use «Desconocida» si no se pudo determinar)")
MENSAJE_CAUSA_DE_DESCARTE = (
    "Seleccione la causa del descarte (use «Desconocida» si no se pudo determinar)")


def validate_lote_de_vacuna(event_type, vaccine_lot_number=None) -> None:
    """`GA-UAT-BREEDER-CRIA-S2` · `SPEC 020 §6` — `RR-31` (`OD-S2-05`): el lote de la vacuna.

    Una vacunación dice con qué lote de vacuna se aplicó: sin ese dato no describe una
    aplicación. Espacios no son texto —tras `strip` el lote sigue vacío—. Quien decide que la
    regla aplica es el llamador: el alta la exige siempre, la edición y la corrección solo
    cuando la modificación toca el campo, para que un histórico sin el dato siga editándose.
    """
    tipo = getattr(event_type, "value", event_type)
    if tipo != EventType.VACCINATION.value:
        return
    if vaccine_lot_number is None or str(vaccine_lot_number).strip() == "":
        raise BusinessRuleViolation(MENSAJE_LOTE_DE_VACUNA, "RR-31")


def validate_motivo_de_la_baja(event_type, cause_id=None, cull_cause_id=None) -> None:
    """`GA-UAT-BREEDER-CRIA-S2` · `SPEC 020 §6` — `RR-32` (`OD-S2-06`): la baja dice por qué.

    La mortalidad declara `cause_id` y el descarte `cull_cause_id`. `NULL` no es un valor: lo
    que no se pudo determinar se registra con el valor explícito compartido «Desconocida». Como
    en `RR-31`, el llamador decide cuándo aplica: solo si la modificación toca ese campo, de modo
    que un evento histórico sin causa sigue siendo legible y editable en otros campos.
    """
    tipo = getattr(event_type, "value", event_type)
    if tipo == EventType.MORTALITY_RECORDING.value and cause_id is None:
        raise BusinessRuleViolation(MENSAJE_CAUSA_DE_MORTALIDAD, "RR-32")
    if tipo == EventType.CULL_RECORDING.value and cull_cause_id is None:
        raise BusinessRuleViolation(MENSAJE_CAUSA_DE_DESCARTE, "RR-32")


MENSAJE_INSPECCION_SIN_CONTENIDO = (
    "Registre al menos un dato de la inspección: un valor, una observación o una evidencia")
MENSAJE_INSPECCION_DE_TRANSPORTE_SIN_CONTENIDO = (
    "Registre al menos un parámetro de la inspección de transporte con un valor válido "
    "(estado de jaulas, densidad, temperatura entre 0 y 50 °C, ventilación, higiene o duración)")
MENSAJE_DISTRIBUCION_SIN_MOVIMIENTOS = (
    "Registre la distribución de aves por galpón o sexo (al menos un movimiento)")
MENSAJE_DISTRIBUCION_NEGATIVA = "La cantidad distribuida no puede ser negativa"
MENSAJE_DISTRIBUCION_EN_CERO = (
    "La distribución debe incluir al menos un ave (la suma no puede ser cero)")
MENSAJE_RECOLECCION_SIN_CANTIDAD = (
    "Registre la cantidad de al menos un tipo de huevo en la recolección")

#: `DEC-12` (`RP-S1-04`, ratificada el 22-12-2026) — los seis parámetros de la inspección de
#: transporte, en un solo sitio para el evento `transport_inspection` y para la inspección que
#: viaja en la salida de aves y en el despacho de huevos.
#:
#: clave canónica (`inspection_details.parameter`) → (clave en `extra_data`, rango admitido o
#: `None` si el parámetro es categórico). `estado de jaulas`, `ventilación` e `higiene` se
#: declaran con un estado elegido o un texto; `densidad`, `temperatura` y `duración` son
#: numéricos y solo valen dentro de su rango:
#:
#: * `temperature`: 0–50 °C, el rango ratificado.
#: * `density`: finita, no negativa y con techo 1000 (aves/m² en la salida, huevos/bandeja en el
#:   despacho). No es una regla de negocio: cualquier valor real queda muy por debajo.
#: * `duration_min`: finita, no negativa y con techo 2880 min (48 h de viaje).
#:
#: Ningún tope sustituye a una decisión de dominio pendiente: solo separan un valor de un absurdo.
INSPECCION_DE_TRANSPORTE: dict[str, tuple[str, tuple[float, float] | None]] = {
    "cage_condition": ("transport_cage_condition", None),
    "density": ("transport_density", (0.0, 1000.0)),
    "temperature": ("transport_temperature", (0.0, 50.0)),
    "ventilation": ("transport_ventilation", None),
    "hygiene": ("transport_hygiene", None),
    "duration_min": ("transport_duration_min", (0.0, 2880.0)),
}


def _con_texto(valor) -> bool:
    """Texto real: ni `None` ni solo espacios."""
    return valor is not None and str(valor).strip() != ""


def _numero(valor) -> float | None:
    """El número finito que declara el valor, o `None` si no es un número.

    El formulario de `transport_inspection` manda los numéricos como texto en
    `inspection_details.value` («22») y el `extra_data` de la salida y del despacho los manda
    como número (o `null` si el campo quedó vacío). `None`, el texto vacío, `NaN`/`inf` y el
    texto no numérico no son una medición.
    """
    if valor is None or isinstance(valor, bool):
        return None
    if isinstance(valor, (int, float)):
        numero = float(valor)
    elif isinstance(valor, str):
        try:
            numero = float(valor.strip())
        except ValueError:
            return None
    else:
        return None
    return numero if math.isfinite(numero) else None


def _en_rango(valor, rango: tuple[float, float]) -> bool:
    """`DEC-12`: número finito dentro del rango admitido del parámetro."""
    numero = _numero(valor)
    return numero is not None and rango[0] <= numero <= rango[1]


def _contenido_de_detalle(detalle, rangos: dict[str, tuple[float, float]] | None = None) -> bool:
    """¿El detalle de inspección aporta contenido?

    `RR-28`: sí cuando trae un valor, un valor numérico o un estado elegido; el nombre del
    parámetro solo identifica *qué* se observó, de modo que sin valor ni estado no dice nada.
    Con `rangos` (`DEC-12`, inspección de transporte) un parámetro numérico solo acredita
    contenido si su medición cae dentro del rango: 90 °C no son una temperatura de transporte.
    """
    def _leer(clave):
        return detalle.get(clave) if isinstance(detalle, dict) else getattr(detalle, clave, None)

    valor, numero, estado = _leer("value"), _leer("value_numeric"), _leer("status")
    rango = (rangos or {}).get(_leer("parameter"))
    if rango is not None:
        return _en_rango(numero if numero is not None else valor, rango)
    return _con_texto(valor) or numero is not None or _con_texto(estado)


def detalle_de_inspeccion_con_contenido(detalle) -> bool:
    """`RR-28`: un detalle aporta contenido si trae un valor, un valor numérico o un estado elegido.

    Acepta un objeto con atributos o un `dict`. El nombre del parámetro solo identifica *qué* se
    observó: sin valor ni estado no dice nada, así que no cuenta.
    """
    return _contenido_de_detalle(detalle)


def inspeccion_de_transporte_con_contenido(inspection_details=None, extra_data=None) -> bool:
    """`DEC-12` (`RP-S1-04`) — **el** validador de la inspección de transporte.

    Decide si una inspección de transporte trae contenido válido: al menos UNO de los seis
    parámetros con un valor válido dentro de su rango (`INSPECCION_DE_TRANSPORTE`), sea una
    fila de `inspection_details` (evento `transport_inspection`) o una clave `transport_*` de
    `extra_data` (salida de aves y despacho de huevos). Un formulario vacío, o con todos los
    valores nulos o vacíos, **no** cuenta como inspección. Ningún parámetro es obligatorio por
    sí solo: basta uno.
    """
    rangos = {clave: rango for clave, (_extra, rango) in INSPECCION_DE_TRANSPORTE.items() if rango}
    if any(_contenido_de_detalle(detalle, rangos) for detalle in (inspection_details or [])):
        return True
    extra = extra_data if isinstance(extra_data, dict) else {}
    for _clave, (clave_extra, rango) in INSPECCION_DE_TRANSPORTE.items():
        valor = extra.get(clave_extra)
        if valor is None:
            continue
        if rango is None:
            if _con_texto(valor):
                return True
        elif _en_rango(valor, rango):
            return True
    return False


def declara_inspeccion_de_transporte(inspection_details=None, extra_data=None) -> bool:
    """¿El cuerpo trae consigo una inspección de transporte?

    La salida de aves y el despacho de huevos pueden registrarse **sin** inspección (`SPEC 015
    D3`: el transporte es opcional). Traer inspección es traer filas en `inspection_details` o
    declarar alguna clave `transport_*` en `extra_data`, aunque su valor sea nulo: el
    formulario que se envía vacío declara las claves con valores vacíos y por eso se distingue
    de la operación que no inspeccionó nada.
    """
    if inspection_details:
        return True
    extra = extra_data if isinstance(extra_data, dict) else {}
    return any(clave_extra in extra
               for _clave, (clave_extra, _rango) in INSPECCION_DE_TRANSPORTE.items())


def validate_contenido_de_inspeccion(event_type, inspection_details=None, observations=None,
                                     n_evidencias: int = 0, extra_data=None) -> None:
    """`GA-UAT-BREEDER-CRIA-S2` · `SPEC 020 §6` — `RR-28` (`OD-S2-02`) y `DEC-12` — `RR-35`.

    **Inspección de granja** (`RR-28`): no se guarda completamente vacía; necesita al menos UNO
    de un detalle con contenido, una observación con texto o una evidencia ya adjunta. El
    contexto (granja, galpón, fecha, inspector) lo exigen `BR-08` y el alta; `lot_id` nulo sigue
    permitido. La evidencia se adjunta después del alta, de modo que en el alta solo cuentan
    detalles y observaciones; en edición y corrección se evalúa el estado candidato.

    **Inspección de transporte** (`DEC-12`, ratificada el 22-12-2026): un solo validador
    (`inspeccion_de_transporte_con_contenido`) para las tres vías que la guardan —el evento
    `transport_inspection`, la salida de aves (`bird_exit`) y el despacho de huevos
    (`egg_dispatch`)—. El evento `transport_inspection` **es** la inspección y siempre exige al
    menos un parámetro con valor válido; la salida y el despacho solo se validan cuando traen
    inspección (`declara_inspeccion_de_transporte`), porque el transporte sigue siendo opcional
    en ellos (`SPEC 015 D3`). Ningún campo se hace obligatorio y las observaciones o evidencias
    no sustituyen a los parámetros. Los datos antiguos no se tocan: la regla vive en las rutas
    de escritura y lo ya guardado se sigue leyendo.
    """
    tipo = getattr(event_type, "value", event_type)
    if tipo in (EventType.TRANSPORT_INSPECTION.value, EventType.BIRD_EXIT.value,
                EventType.EGG_DISPATCH.value):
        es_la_inspeccion = tipo == EventType.TRANSPORT_INSPECTION.value
        if not es_la_inspeccion and not declara_inspeccion_de_transporte(
                inspection_details, extra_data):
            return
        if inspeccion_de_transporte_con_contenido(inspection_details, extra_data):
            return
        raise BusinessRuleViolation(MENSAJE_INSPECCION_DE_TRANSPORTE_SIN_CONTENIDO, "RR-35")
    if tipo != EventType.FARM_INSPECTION.value:
        return
    if any(_contenido_de_detalle(d) for d in (inspection_details or [])):
        return
    if _con_texto(observations) or (n_evidencias or 0) > 0:
        return
    raise BusinessRuleViolation(MENSAJE_INSPECCION_SIN_CONTENIDO, "RR-28")


def cantidad_informada_de_huevo(fila) -> bool:
    """¿La fila de huevos **declara** su cantidad?

    «Informada» no es «mayor que cero» ni «distinta de `None`»: en el contrato real del API
    `EggMovementSchema.quantity` es un entero con valor por omisión `0`, de modo que la fila que
    **omite** la clave y la que envía `0` llegan al validador con el mismo número. Se
    distinguen por `model_fields_set` (pydantic v2): solo la fila que declara `quantity` —con
    cualquier valor `>= 0`— informó una cantidad; la que la omite no informó nada. Las filas ya
    persistidas (que no traen `model_fields_set`) se leen por su columna: su cantidad es la que
    quedó guardada.
    """
    declarados = getattr(fila, "model_fields_set", None)
    if declarados is not None:
        return "quantity" in declarados and getattr(fila, "quantity", None) is not None
    return getattr(fila, "quantity", None) is not None


def validate_cantidades_de_recoleccion(event_type, egg_movements=None) -> None:
    """`DEC-09` (`RP-S1-01`, ratificada el 22-12-2026) — `RR-36`: la recolección informa cantidades.

    Una recolección de huevos **sin ninguna cantidad informada** (`UNKNOWN`: ningún tipo de
    huevo declara su cantidad) se rechaza: no describe una recolección. Con al menos una
    cantidad informada la recolección sigue válida como hasta ahora.

    Límites ratificados, que esta regla respeta:

    * el **cero explícito** es un dato informado: una recolección con cantidades informadas
      —incluido `0` junto a otra positiva, o todas en `0`— conserva su comportamiento actual. El
      estado `KNOWN_ZERO` como declaración explícita de «jornada sin producción» **no** está
      ratificado y aquí no se implementa; tampoco se endurece a «al menos una cantidad > 0»
      (alternativa B, no ratificada);
    * `UNKNOWN` nunca se convierte en cero: un registro **incompleto** (algún tipo sin dato) no
      se rellena, ni aquí ni al persistir; no se inventan filas para los tipos que no se
      enviaron;
    * los históricos vacíos siguen legibles: la regla vive en la ruta de alta y no reescribe
      nada.
    """
    tipo = getattr(event_type, "value", event_type)
    if tipo != EventType.EGG_COLLECTION.value:
        return
    if any(cantidad_informada_de_huevo(fila) for fila in (egg_movements or [])):
        return
    raise BusinessRuleViolation(MENSAJE_RECOLECCION_SIN_CANTIDAD, "RR-36")


def validate_distribucion_con_aves(event_type, bird_movements=None) -> None:
    """`GA-UAT-BREEDER-CRIA-S2` · `SPEC 020 §6` — `RR-29` (`OD-S2-03`).

    Una distribución representa una distribución física real: al menos un movimiento, cada
    cantidad >= 0 y la suma > 0. No se fabrica un movimiento cero. Las validaciones de saldo y de
    capacidad del galpón siguen donde estaban.
    """
    tipo = getattr(event_type, "value", event_type)
    if tipo != EventType.BIRD_DISTRIBUTION.value:
        return
    cantidades = [(getattr(fila, "quantity", None) or 0) for fila in (bird_movements or [])]
    if not cantidades:
        raise BusinessRuleViolation(MENSAJE_DISTRIBUCION_SIN_MOVIMIENTOS, "RR-29")
    if any(c < 0 for c in cantidades):
        raise BusinessRuleViolation(MENSAJE_DISTRIBUCION_NEGATIVA, "RR-29")
    if sum(cantidades) <= 0:
        raise BusinessRuleViolation(MENSAJE_DISTRIBUCION_EN_CERO, "RR-29")


def validate_segregation(registered_by_id: int, action_user_id: int, action: str = "aprobar") -> None:
    """BR-14: Operator cannot approve own data. Enforces segregation of duties."""
    if registered_by_id == action_user_id:
        raise BusinessRuleViolation(
            f"Un operador no puede {action} sus propios registros (segregación de funciones)",
            "BR-14",
        )


def validate_sap_edit_lock(event_status: str) -> None:
    """BR-15: Records sent to SAP cannot be edited directly."""
    locked_statuses = ("sent_to_sap", "sap_confirmed", "consolidated")
    if event_status in locked_statuses:
        raise BusinessRuleViolation(
            f"Registros enviados a SAP no pueden editarse (estado: {event_status}). "
            "Requiere reverso, corrección auditada o nuevo movimiento autorizado.",
            "BR-15",
        )


async def validate_house_capacity(db: AsyncSession, house_id: int, quantity: int) -> None:
    """G-R04 / BR-17: Bird placement cannot exceed house capacity."""
    if house_id is None:
        return
    from ..masters.models import House
    result = await db.execute(select(House).where(House.id == house_id))
    house = result.scalar_one_or_none()
    if not house:
        raise BusinessRuleViolation(f"Galpón {house_id} no encontrado", "BR-17")
    if house.capacity and quantity > house.capacity:
        raise BusinessRuleViolation(
            f"Cantidad de aves ({quantity}) excede la capacidad del galpón ({house.capacity})",
            "BR-17",
        )


async def validate_house_capacity_by_rows(
    db: AsyncSession, fallback_house_id: int | None, movimientos,
) -> None:
    """`R-211` · `BR-17` **por fila**: cada `target_house_id` se compara con su capacidad.

    La recepción captura filas por galpón; validar la Σ del evento contra un solo galpón (el
    `house_id` del evento) rechazaba un reparto válido (500+500 a dos galpones de 500 ⇒ 400
    falso) y el mensaje no decía qué galpón. Aquí la Σ es **por destino**: las filas sin
    `target_house_id` caen al `house_id` del evento (contrato F-01e de la UI, hoy el camino
    real de la API).

    `C-02` (decisión del propietario, defecto A): se valida el evento; el exceso
    **acumulado** entre eventos al mismo galpón queda como residual documentado.
    """
    from ..masters.models import House

    grupos: dict[int, int] = {}
    for bm in movimientos:
        destino = bm.target_house_id or fallback_house_id
        if destino is None or (bm.quantity or 0) <= 0:
            continue
        grupos[destino] = grupos.get(destino, 0) + bm.quantity

    for casa_id, cantidad in sorted(grupos.items()):
        casa = (await db.execute(
            select(House).where(House.id == casa_id))).scalar_one_or_none()
        if casa is None:
            raise BusinessRuleViolation(f"Galpón {casa_id} no encontrado", "BR-17")
        if casa.capacity and cantidad > casa.capacity:
            raise BusinessRuleViolation(
                f"La operación excede la capacidad del galpón {casa.name} "
                f"({casa.capacity} aves): se intentan registrar {cantidad}",
                "BR-17",
            )


async def validate_oc_limit(
    db: AsyncSession,
    sap_document_ref: str | None,
    quantity_received: int,
    company_id: int | None = None,
    exclude_event_id: int | None = None,
) -> None:
    """`G-R05` / `BR-18`. La cantidad **acumulada** no puede exceder la orden de compra.

    `OD-04`, resuelta por el propietario: *una misma orden de compra puede recibirse mediante
    múltiples entregas parciales*. De ahí que repetir la referencia no sea un error y que la
    protección recaiga sobre el acumulado.

    Antes se comparaba **solo la recepción en curso**, de modo que tres entregas de 400 contra
    una orden de 1000 pasaban las tres y sumaban 1200: el límite nunca llegó a comprobarse.

    Qué cuenta para el acumulado sigue el precedente de `_suma_neta` (`OD-19`): la suma es
    **neta**. El original revertido sigue contando en su signo (la historia dice que ocurrió)
    y su contrapartida efectiva resta exactamente lo mismo: por eso basta excluir `REVERSED`
    —ambos miembros del par comparten estado— y, además, toda contrapartida
    (`id ∈ reversals.reversal_event_id`): una contrapartida pendiente o rechazada **no es**
    una recepción y no puede sumar. El original mientras no sea `REVERSED` sí cuenta: la
    entrega ocurrió hasta que el reverso sea efectivo (`OD-19 §2`).

    Sin tolerancia: ninguna fuente normativa la establece. Y sin cierre automático de la
    orden: `OD-04` respondió si caben entregas parciales, no qué ocurre al completarla.
    """
    if not sap_document_ref:
        return
    from ..integrations.sap.models import SapReference, SapReferenceType
    from .models import Reversal

    consulta = select(SapReference).where(
        SapReference.sap_code == sap_document_ref,
        SapReference.ref_type == SapReferenceType.PURCHASE_ORDER,
    )
    # La orden se busca **dentro de la compañía del actor**: una referencia ajena se comporta
    # como inexistente, en lugar de imponer su cantidad sobre una recepción que no le toca.
    if company_id is not None:
        consulta = consulta.where(SapReference.company_id == company_id)
    oc = (await db.execute(consulta)).scalar_one_or_none()
    if oc is None or oc.quantity is None:
        return

    acumulado_q = (
        select(func.coalesce(func.sum(BirdMovement.quantity), 0))
        .join(OperationalEvent, BirdMovement.event_id == OperationalEvent.id)
        .where(
            OperationalEvent.sap_document_ref == sap_document_ref,
            OperationalEvent.event_type == EventType.BIRD_RECEPTION,
            OperationalEvent.status.not_in([EventStatus.CANCELLED, EventStatus.REVERSED]),
            # `R-193` · `OD-19 §2`: una contrapartida —pendiente o rechazada— no es una
            # recepción; solo suma el original vigente, y el par efectivo ya queda fuera
            # por estado.
            OperationalEvent.id.not_in(
                select(Reversal.reversal_event_id).where(
                    Reversal.reversal_event_id.is_not(None))),
        )
    )
    if company_id is not None:
        acumulado_q = acumulado_q.where(OperationalEvent.company_id == company_id)
    if exclude_event_id is not None:
        acumulado_q = acumulado_q.where(OperationalEvent.id != exclude_event_id)

    acumulado = int((await db.execute(acumulado_q)).scalar() or 0)
    total = acumulado + quantity_received
    if total > oc.quantity:
        raise BusinessRuleViolation(
            f"La recepción de {quantity_received} elevaría lo recibido contra la OC "
            f"{sap_document_ref} a {total}, por encima de las {int(oc.quantity)} ordenadas "
            f"(ya recibidas: {acumulado}).",
            "BR-18",
        )


def _es_orden_de_compra(ref) -> bool:
    """`True` si la referencia es una orden de compra, con el tipo como enum o como texto."""
    from ..integrations.sap.models import SapReferenceType

    tipo = getattr(ref, "ref_type", None)
    return getattr(tipo, "value", tipo) == SapReferenceType.PURCHASE_ORDER.value


def _plantas_del_desglose(extra_data) -> list[str]:
    """Las claves de centro (`WERKS`) declaradas en `extra_data["items"]`, sin repetir."""
    items = extra_data.get("items") if isinstance(extra_data, dict) else None
    if not items:
        return []
    plantas: list[str] = []
    for item in items:
        planta = item.get("plant") if isinstance(item, dict) else None
        if planta and planta not in plantas:
            plantas.append(planta)
    return plantas


def _cadena_unica_del_desglose(extra_data, cadena_por_planta: dict[str, str | None]) -> str | None:
    """La cadena productiva **única** de la orden, o `None` si no es derivable.

    `BR-23`: la cadena de una OC es conocida solo cuando el desglose existe, **todos** sus
    centros tienen mapping con `business_unit_code` no nulo y todas las filas apuntan a la
    misma cadena. Un desglose vacío, un centro sin mapping, uno sin cadena declarada o dos
    cadenas distintas dejan el atributo desconocido —y entonces la regla no aplica.
    """
    items = extra_data.get("items") if isinstance(extra_data, dict) else None
    if not items:
        return None
    unidades: list[str] = []
    for item in items:
        planta = item.get("plant") if isinstance(item, dict) else None
        cadena = cadena_por_planta.get(planta) if planta else None
        if not cadena:
            return None
        unidades.append(cadena)
    return unidades[0] if len(set(unidades)) == 1 else None


async def _cadenas_por_planta(db: AsyncSession, plantas: list[str],
                              company_id: int | None) -> dict[str, str | None]:
    """`business_unit_code` de cada centro declarado, según su mapping `PLANT` vigente."""
    if not plantas:
        return {}
    from ..integrations.sap.inbound.models import SapEntityMapping

    consulta = select(SapEntityMapping.sap_key, SapEntityMapping.business_unit_code).where(
        SapEntityMapping.entity_type == "PLANT",
        SapEntityMapping.is_active.is_(True),
        SapEntityMapping.sap_key.in_(plantas),
    )
    if company_id is not None:
        consulta = consulta.where(SapEntityMapping.company_id == company_id)
    return {clave: cadena for clave, cadena in (await db.execute(consulta)).all()}


async def derive_oc_business_unit(db: AsyncSession, sap_document_ref: str | None,
                                  company_id: int | None = None) -> str | None:
    """`BR-23`. La cadena productiva (**informativa**) de la orden de compra, si se conoce.

    Se deriva del `business_unit_code` del mapping `PLANT` de **todos** los `items` de la
    `SapReference` (`PURCHASE_ORDER`, misma empresa). Devuelve el código solo cuando el
    conjunto de unidades tiene tamaño uno; en cualquier otro caso —OC inexistente, sin
    desglose, centro sin mapping o desglose mixto— devuelve `None` (cadena desconocida).

    El `business_unit_code` es **informativo** para el control de acceso (`OD-16.c`): no
    habilita unidades ni concede ni deniega permisos. Aquí se usa únicamente como atributo
    de la orden —coherencia de datos entre la cadena de la OC y la del lote—, nunca como
    credencial.
    """
    if not sap_document_ref:
        return None
    from ..integrations.sap.models import SapReference, SapReferenceType

    consulta = select(SapReference).where(
        SapReference.sap_code == sap_document_ref,
        SapReference.ref_type == SapReferenceType.PURCHASE_ORDER,
    )
    # Igual que `BR-18`: la orden se busca dentro de la empresa del actor; una referencia
    # ajena se comporta como inexistente.
    if company_id is not None:
        consulta = consulta.where(SapReference.company_id == company_id)
    oc = (await db.execute(consulta)).scalar_one_or_none()
    if oc is None:
        return None
    cadena_por_planta = await _cadenas_por_planta(db, _plantas_del_desglose(oc.extra_data),
                                                  company_id)
    return _cadena_unica_del_desglose(oc.extra_data, cadena_por_planta)


async def derive_oc_business_units(db: AsyncSession, references, company_id: int | None = None
                                   ) -> dict[int, str | None]:
    """La misma derivación de `BR-23` para un lote de referencias, con **una** consulta.

    Pensada para el listado de referencias: calcula en memoria la cadena de la página en
    lugar de abrir un join por fila. Devuelve `{id: código | None}`; las referencias que no
    son órdenes de compra quedan en `None` (no tienen cadena derivable).
    """
    ordenes = [ref for ref in references if _es_orden_de_compra(ref)]
    plantas = sorted({planta for ref in ordenes for planta in _plantas_del_desglose(ref.extra_data)})
    cadena_por_planta = await _cadenas_por_planta(db, plantas, company_id)
    return {
        ref.id: _cadena_unica_del_desglose(ref.extra_data, cadena_por_planta)
        for ref in references
    }


async def validate_oc_business_unit(
    db: AsyncSession,
    sap_document_ref: str | None,
    lot_bird_type,
    lot_code: str | None = None,
    company_id: int | None = None,
) -> None:
    """`BR-23`. Una OC de otra cadena productiva no puede recibirse en el lote.

    El contrato es deliberadamente estrecho: la regla **solo** bloquea cuando la cadena de la
    orden es conocida (`derive_oc_business_unit`) y difiere de la del lote. Todo lo demás
    —sin desglose, sin mapping, desglose mixto, lote sin cadena u orden inexistente— pasa.

    `business_unit_code` es informativo para el control de acceso (`OD-16.c`): se usa como
    atributo de la orden para la coherencia de los datos, no para conceder ni denegar acceso.
    """
    cadena_oc = await derive_oc_business_unit(db, sap_document_ref, company_id)
    if cadena_oc is None:
        return
    cadena_lote = getattr(lot_bird_type, "value", lot_bird_type)
    if cadena_lote is None or cadena_lote == cadena_oc:
        return
    raise BusinessRuleViolation(
        f"La orden de compra {sap_document_ref} pertenece a la cadena {cadena_oc}; "
        f"el lote {lot_code} es de {cadena_lote}",
        "BR-23",
    )


async def validate_period_open(db: AsyncSession, event_date) -> None:
    """G-R12 / BR-19: Cannot register events in closed SAP periods (>90 days)."""
    from datetime import date
    today = date.today()
    if isinstance(event_date, str):
        from datetime import datetime as dt
        event_date = dt.strptime(event_date, "%Y-%m-%d").date()
    if hasattr(event_date, 'date'):
        event_date = event_date.date()
    days_ago = (today - event_date).days
    if days_ago > 90:
        raise BusinessRuleViolation(
            f"La fecha del evento ({event_date}) está en un período cerrado (+90 días). "
            "Requiere autorización especial.",
            "BR-19",
        )
    # R-30: la comparación `> 90` dejaba pasar cualquier fecha futura, porque `days_ago`
    # se vuelve negativo. Un evento operativo que todavía no ha ocurrido no puede
    # registrarse. Se admite un día de holgura porque el servidor mide en su propia zona
    # horaria y un operador al este puede estar viviendo ya el día siguiente.
    if days_ago < -1:
        raise BusinessRuleViolation(
            f"La fecha del evento ({event_date}) es futura. "
            "Solo pueden registrarse operaciones ya ocurridas.",
            "BR-19",
        )


#: `DEC-08` / `DEC-13` · `RR-38`: los dos eventos de incubadora cuya ubicación operativa es la
#: **planta** del lote y no una granja ni un galpón. Un lote de incubadora con planta no tiene
#: por qué inventarse una granja para poder recibir huevos o despachar pollitos.
EVENTOS_UBICADOS_POR_LA_PLANTA_DEL_LOTE = frozenset({"egg_reception_hatchery", "chick_dispatch"})


async def validate_farm_house(event_type: str, farm_id: int | None, house_id: int | None,
                              lote_con_planta: bool = False) -> None:
    """F-03 / BR-08: Movements require farm/house when applicable.

    `lote_con_planta` (`DEC-08` / `DEC-13`, opcional y con valor por omisión) declara que el lote
    del evento tiene **planta incubadora** declarada: en la recepción de huevos en incubadora y
    en el despacho de pollitos —`EVENTOS_UBICADOS_POR_LA_PLANTA_DEL_LOTE`— la planta **es** la
    ubicación operativa y no se exige granja ni galpón. Si se informan, se aceptan tal cual.
    Los demás eventos y los lotes sin planta conservan la regla estricta, con los mismos
    mensajes.
    """
    # Hatchery inspections are machine-scoped and can be recorded without lot/farm/house.
    if event_type == "hatchery_inspection":
        return

    if lote_con_planta and event_type in EVENTOS_UBICADOS_POR_LA_PLANTA_DEL_LOTE:
        return

    location_events = {
        "bird_reception", "bird_distribution", "bird_transfer", "bird_exit",
        "farm_inspection", "transport_inspection", "egg_collection",
        "egg_dispatch", "egg_reception_hatchery", "chick_dispatch",
    }
    if event_type in location_events:
        if farm_id is None or farm_id <= 0:
            raise BusinessRuleViolation(f"El evento '{event_type}' requiere una granja asignada", "BR-08")
        if house_id is None or house_id <= 0:
            if event_type == "farm_inspection":
                raise BusinessRuleViolation("La inspección de granja requiere al menos un galpón", "BR-08")
            raise BusinessRuleViolation(f"El evento '{event_type}' requiere un galpón asignado", "BR-08")


#: `DEC-04` (`RR-37`, ratificada por la propietaria el 23-12-2026): la máquina de la planta en
#: la carga de incubación y en la transferencia a nacedora. Los mensajes se leen en el
#: formulario, junto al dato; el identificador de la regla viaja solo en `BusinessRuleViolation`.
MENSAJE_INCUBADORA_OBLIGATORIA_EN_CARGA = (
    "Seleccione la incubadora de la planta para registrar la carga de incubación")
MENSAJE_NACEDORA_OBLIGATORIA_EN_TRANSFERENCIA = (
    "Seleccione la nacedora de la planta para registrar la transferencia a nacedora")


def _campo_de_la_fila(fila, campo: str):
    """Lee un campo de una fila de `hatchery_params`, sea modelo pydantic o `dict`."""
    if isinstance(fila, dict):
        return fila.get(campo)
    return getattr(fila, campo, None)


def exigir_maquina_en_las_filas(filas, campo_maquina: str, campo_cantidad: str,
                                mensaje: str) -> None:
    """`DEC-04` · `RR-37`: la operación declara su máquina y ninguna fila con cantidad la omite.

    Cuenta como cumplido si **al menos una** fila declara la máquina del tipo correcto —la
    incubadora en la carga, la nacedora en la transferencia; no son intercambiables— y **toda**
    fila con cantidad mayor que cero la declara. Una fila en cero no exime de la máquina.
    """
    fichas = list(filas or [])
    declara = any(_campo_de_la_fila(f, campo_maquina) is not None for f in fichas)
    sin_maquina_con_cantidad = any(
        (_campo_de_la_fila(f, campo_cantidad) or 0) > 0
        and _campo_de_la_fila(f, campo_maquina) is None
        for f in fichas)
    if not declara or sin_maquina_con_cantidad:
        raise BusinessRuleViolation(mensaje, "RR-37")


#: `GA-UAT-HATCHERY-S1` · `SPEC 021` B1..B4: una operación de incubadora no se guarda vacía.
def validate_minimos_de_incubadora(event_type, egg_movements=None, hatchery_params=None,
                                   inspection_details=None, observations=None,
                                   n_evidencias: int = 0) -> None:
    """El dato sin el cual la operación no dice nada, por tipo de evento.

    No exige planta, origen ni orden —decisiones pendientes del propietario—, pero sí la
    máquina de la operación en la carga y en la transferencia (`DEC-04`, `RR-37`): incubadora
    y nacedora, cada una en su evento.
    """
    tipo = getattr(event_type, "value", event_type)
    huevos = [(getattr(m, "egg_type", None), getattr(m, "quantity", None) or 0)
              for m in (egg_movements or [])]
    params = list(hatchery_params or [])
    if tipo == EventType.HATCHERY_INSPECTION.value:
        medido = any(getattr(p, c, None) is not None
                     for p in params for c in ("temperature", "humidity", "co2"))
        detalle = any(detalle_de_inspeccion_con_contenido(d) for d in (inspection_details or []))
        if not (medido or detalle or _con_texto(observations) or (n_evidencias or 0) > 0):
            raise BusinessRuleViolation(
                "Registre al menos un dato de la inspección: temperatura, humedad, CO₂ u observación",
                "RR-28")
    elif tipo == EventType.EGG_RECEPTION_HATCHERY.value:
        if sum(q for t, q in huevos if t == "fertile") <= 0:
            raise BusinessRuleViolation(
                "Indique la cantidad de huevos fértiles recibidos (mayor que cero)", "HS1-B2")
    elif tipo in (EventType.EGG_RECEPTION_CLASSIFICATION.value, EventType.OVOSCOPY.value):
        if not any(q > 0 for _tipo, q in huevos):
            raise BusinessRuleViolation("Indique la cantidad de al menos una clase de huevo", "HS1-B3")
    elif tipo == EventType.TRANSFER_TO_HATCHER.value:
        if sum(getattr(p, "quantity_transferred", None) or 0 for p in params) <= 0:
            raise BusinessRuleViolation(
                "Indique la cantidad de huevos transferidos (mayor que cero)", "HS1-B4")
        # `DEC-04` · `RR-37`: con la cantidad ya informada, la transferencia dice a qué nacedora.
        exigir_maquina_en_las_filas(params, "hatcher_id", "quantity_transferred",
                                    MENSAJE_NACEDORA_OBLIGATORIA_EN_TRANSFERENCIA)
    elif tipo == EventType.INCUBATION_LOAD.value:
        # `DEC-04` · `RR-37`: la carga dice en qué incubadora; un `hatcher_id` no la sustituye.
        exigir_maquina_en_las_filas(params, "incubator_id", "quantity_loaded",
                                    MENSAJE_INCUBADORA_OBLIGATORIA_EN_CARGA)


async def validate_equipos_de_incubacion(db: AsyncSession, hatchery_params=None) -> None:
    """`SPEC 021` B5: una referencia nueva a máquina exige que esté activa y sea de la planta declarada.

    La pertenencia a la empresa ya la verificó `verificar_catalogos_del_evento`.
    """
    from ..masters.models import Hatcher, Incubator

    for p in hatchery_params or []:
        for modelo, campo, etiqueta in ((Incubator, "incubator_id", "incubadora"),
                                        (Hatcher, "hatcher_id", "nacedora")):
            valor = getattr(p, campo, None)
            if valor is None:
                continue
            fila = (await db.execute(
                select(modelo.hatchery_id, modelo.is_active).where(modelo.id == valor))).one_or_none()
            if fila is None:
                raise BusinessRuleViolation(f"La {etiqueta} no existe", "BR-07")
            if fila[1] is False:
                raise BusinessRuleViolation(f"La {etiqueta} seleccionada está inactiva", "BR-07")
            if p.hatchery_id is not None and fila[0] != p.hatchery_id:
                raise BusinessRuleViolation(
                    f"La {etiqueta} no pertenece a la planta seleccionada", "BR-07")


#: `DEC-11` / `DEC-10` (ratificadas): el destino del despacho de huevos es una **planta**
#: incubadora (`operational_events.destination_hatchery_id`), y despachar a planta obliga a
#: declarar el transporte. Los mensajes se leen en el formulario, junto al dato; el
#: identificador de la regla viaja solo en `BusinessRuleViolation`.
MENSAJE_DESPACHO_SIN_DESTINO = "Indique el destino del despacho de huevos"
MENSAJE_TRANSPORTE_OBLIGATORIO_EN_DESPACHO = (
    "El transporte es obligatorio cuando los huevos se despachan a una planta incubadora")


def exigir_destino_y_transporte_del_despacho(destination_hatchery_id, incubator_id,
                                            destination_farm_id, transport_id) -> None:
    """`DEC-11` / `DEC-10` · `RR-40` y `RR-41`: el destino del despacho y su transporte.

    Dos reglas, en este orden, y solo para el **alta**:

    (a) `RR-40`: el despacho declara a dónde va. Vale cualquiera de los tres destinos que el
        contrato admite —la planta (`destination_hatchery_id`), la máquina de la incubadora
        del formato anterior (`incubator_id`, todavía aceptado en la transición) o la granja
        (`destination_farm_id`)—; sin ninguno de los tres el despacho no dice nada;
    (b) `RR-41`: si el destino efectivo es una **planta** —`destination_hatchery_id` o la
        máquina que la representa en el formato anterior— el transporte es obligatorio.

    **No es retroactiva**: se evalúa solo al crear el evento; la edición (`PUT`) no la
    reevalúa, de modo que un despacho histórico guardado sin destino ni transporte sigue
    siendo editable en sus demás campos.
    """
    if destination_hatchery_id is None and incubator_id is None and destination_farm_id is None:
        raise BusinessRuleViolation(MENSAJE_DESPACHO_SIN_DESTINO, "RR-40")
    if (destination_hatchery_id is not None or incubator_id is not None) and transport_id is None:
        raise BusinessRuleViolation(MENSAJE_TRANSPORTE_OBLIGATORIO_EN_DESPACHO, "RR-41")


#: `DEC-06` (fase 1, ratificada): el despacho de pollitos declara su **granja** destino
#: (`operational_events.destination_farm_id`), y ha de ser una granja de la empresa. El mensaje
#: se lee en el formulario, junto al dato; el identificador de la regla viaja solo en
#: `BusinessRuleViolation`.
MENSAJE_DESPACHO_DE_POLLITOS_SIN_DESTINO = "Indique la granja destino del despacho de pollitos"


def exigir_destino_del_despacho_de_pollitos(destination_farm_id) -> None:
    """`DEC-06` · `RR-42`: el despacho de pollitos declara la granja propia a la que va.

    Una sola regla, y solo para el **alta**: sin `destination_farm_id` el despacho de pollitos
    no dice a dónde lleva las aves. La pertenencia de la granja a la empresa efectiva —y su
    existencia— no se comprueba aquí: la verifica `verificar_ubicacion` (`BR-07`, `tenancy.py`)
    antes que esta regla, con el mismo mensaje que para cualquier otra ubicación del evento.

    **No es retroactiva**: se evalúa al crear el evento; un despacho histórico guardado sin
    granja destino sigue siendo editable en sus demás campos, y la edición solo la exige cuando
    se retira la granja que el despacho ya declaraba.
    """
    if destination_farm_id is None:
        raise BusinessRuleViolation(MENSAJE_DESPACHO_DE_POLLITOS_SIN_DESTINO, "RR-42")
