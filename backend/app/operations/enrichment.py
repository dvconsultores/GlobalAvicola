"""
Enriquecimiento **aditivo** de los listados.

Los listados (`/lots`, `/operations`, bandejas de revisión y aprobación) devuelven
instancias ORM. Para que la UI muestre nombres en lugar de ids se anotan sobre cada
instancia atributos **no mapeados** —el mismo patrón que
`integrations.sap.service._anotar_cadena_de_las_ordenes`— y los esquemas `Read` los
declaran como campos opcionales. No se persiste nada ni se altera la fila: el atributo
solo viaja en la respuesta.

El coste es acotado: un número fijo de consultas por página (lotes, granjas, naves,
usuarios y, para lo de incubadora, parámetros, aperturas, máquinas y plantas) con
`.in_(ids)` sobre los ids ya filtrados por empresa, de modo que aquí no se repite ningún
filtro de alcance.

`HS1-A1` (`GA-UAT-HATCHERY-S1`): un lote de planta incubadora no tiene granja ni nave.
El nombre de la planta (`farm_name`) y el de la máquina (`house_name`, incubadora o
nacedora) se resuelven **en lectura** desde `HatcheryParams` del evento y `HatcheryOpening`
del lote: sin migración, sin escribir en las filas y sin casar nada por nombre.
"""
from sqlalchemy import and_, or_, select

from ..auth.models import User
from ..masters.models import Farm, Hatchery, Hatcher, House, Incubator, Lot

__all__ = ["anotar_nombres", "anotar_nombres_de_lotes", "destino_del_despacho_de_huevos",
           "predicado_de_granja", "ubicacion_de_lote"]

#: Operaciones de la etapa incubadora: ocurren en la planta aunque el lote sea de otra cadena.
#: Los parámetros de incubadora por sí solos no bastan: `egg_dispatch` guarda en ellos la
#: incubadora **destino** y su origen sigue siendo la granja.
TIPOS_DE_PLANTA = (
    "egg_reception_classification", "egg_reception_hatchery", "incubation_load", "ovoscopy",
    "transfer_to_hatcher", "birth_registration", "chick_dispatch", "hatchery_inspection",
)
#: `bird_type` de un lote de planta incubadora.
TIPO_DE_AVE_PLANTA = "hatchery"


def _ids(valores) -> list[int]:
    return sorted({v for v in valores if v is not None})


def _valor(enum_o_texto):
    """Valor plano de un enum (`str, Enum`) o el propio texto."""
    return getattr(enum_o_texto, "value", enum_o_texto)


def destino_del_despacho_de_huevos(destination_hatchery_id: int | None,
                                   incubator_id: int | None,
                                   planta_de_la_incubadora: int | None) -> int | None:
    """`DEC-11` · `RR-40`: la planta incubadora destino **efectiva** de un despacho de huevos.

    Helpers **puro** —no consulta ni escribe— y único: lo usan el alta (para guardar la
    columna) y la lectura (`anotar_nombres`, para los campos `planta_destino*`). Manda la
    columna `destination_hatchery_id` cuando el despacho la declara; si no, la planta de la
    incubadora que el formato transitorio guardó en `hatchery_params[0].incubator_id`, que
    quien llama resuelve (`planta_de_la_incubadora`). Sin ninguna de las dos, `None`: no se
    inventa una planta ni se reescribe ningún registro histórico.
    """
    if destination_hatchery_id is not None:
        return destination_hatchery_id
    if incubator_id is None:
        return None
    return planta_de_la_incubadora


def predicado_de_granja(farm_id: int):
    """Filtro de granja: la del evento o, si no la guardó, la de su lote."""
    from .models import OperationalEvent

    return or_(
        OperationalEvent.farm_id == farm_id,
        and_(OperationalEvent.farm_id.is_(None),
             OperationalEvent.lot_id.in_(select(Lot.id).where(Lot.farm_id == farm_id))),
    )


async def _nombres(db, modelo, ids: list[int]) -> dict[int, str]:
    """`{id: name}` de un catálogo con nombre, en una sola consulta."""
    if not ids:
        return {}
    filas = await db.execute(select(modelo.id, modelo.name).where(modelo.id.in_(ids)))
    return dict(filas.all())


async def _maquinas(db, incubadora_ids: list[int], nacedora_ids: list[int]):
    """`{id: (nombre, hatchery_id)}` de incubadoras y nacedoras, en dos consultas."""
    incubadoras: dict[int, tuple[str, int]] = {}
    if incubadora_ids:
        filas = await db.execute(
            select(Incubator.id, Incubator.name, Incubator.hatchery_id)
            .where(Incubator.id.in_(incubadora_ids))
        )
        incubadoras = {i: (n, h) for i, n, h in filas.all()}

    nacedoras: dict[int, tuple[str, int]] = {}
    if nacedora_ids:
        filas = await db.execute(
            select(Hatcher.id, Hatcher.name, Hatcher.hatchery_id)
            .where(Hatcher.id.in_(nacedora_ids))
        )
        nacedoras = {i: (n, h) for i, n, h in filas.all()}

    return incubadoras, nacedoras


def _maquina(incubadoras, nacedoras, incubator_id, hatcher_id) -> tuple[str | None, int | None]:
    """`(nombre, hatchery_id)` de la máquina referenciada; `(None, None)` si no hay dato."""
    if incubator_id is not None and incubator_id in incubadoras:
        return incubadoras[incubator_id]
    if hatcher_id is not None and hatcher_id in nacedoras:
        return nacedoras[hatcher_id]
    return None, None

async def anotar_nombres(db, eventos: list) -> None:
    """Anota `lot_code`, `lot_bird_type`, `farm_name`, `house_name`, `planta_destino*` y `registered_by_name`.

    `lot_bird_type` es el `bird_type` del lote en texto (o `None`). En los eventos de
    incubadora el nombre de la planta y el de la máquina salen del propio evento
    (`HatcheryParams`), de sus `farm_id`/`house_id` o, en su defecto, de la apertura del
    lote. `registered_by_name` es "nombre apellidos" y cae al usuario cuando no hay nombre
    declarado (hay cuentas técnicas que no lo tienen). `planta_destino` y
    `planta_destino_nombre` son el destino de un despacho de huevos (`DEC-11`), leído con
    `destino_del_despacho_de_huevos`.
    """
    if not eventos:
        return

    # Import diferido: `operations.models` y `cutover.models` ya dependen de `enrichment`
    # a través de sus servicios, y un import de módulo cerraría el ciclo.
    from ..cutover.models import HatcheryOpening
    from .models import HatcheryParams

    lot_ids = _ids(getattr(ev, "lot_id", None) for ev in eventos)
    event_ids = _ids(getattr(ev, "id", None) for ev in eventos)
    user_ids = _ids(getattr(ev, "registered_by_id", None) for ev in eventos)

    lotes: dict[int, tuple] = {}
    if lot_ids:
        filas = await db.execute(
            select(Lot.id, Lot.lot_code, Lot.farm_id, Lot.house_id, Lot.bird_type)
            .where(Lot.id.in_(lot_ids))
        )
        lotes = {lid: (cod, fid, hid, _valor(bt))
                 for lid, cod, fid, hid, bt in filas.all()}
    codigos = {lid: datos[0] for lid, datos in lotes.items()}

    # `select` propio sobre `HatcheryParams`: la relación del ORM no se usa aquí.
    parametros: dict[int, tuple] = {}
    if event_ids:
        filas = await db.execute(
            select(HatcheryParams.event_id, HatcheryParams.hatchery_id,
                   HatcheryParams.incubator_id, HatcheryParams.hatcher_id)
            .where(HatcheryParams.event_id.in_(event_ids))
            .order_by(HatcheryParams.id)
        )
        for eid, planta_id, incub_id, naced_id in filas.all():
            parametros.setdefault(eid, (planta_id, incub_id, naced_id))

    aperturas: dict[int, tuple] = {}
    if lot_ids:
        filas = await db.execute(
            select(HatcheryOpening.lot_id, HatcheryOpening.hatchery_id,
                   HatcheryOpening.incubator_id, HatcheryOpening.hatcher_id)
            .where(HatcheryOpening.lot_id.in_(lot_ids))
        )
        aperturas = {lid: (h, i, n) for lid, h, i, n in filas.all()}

    incubadoras, nacedoras = await _maquinas(
        db,
        _ids([p[1] for p in parametros.values()] + [a[1] for a in aperturas.values()]),
        _ids([p[2] for p in parametros.values()] + [a[2] for a in aperturas.values()]),
    )
    plantas = await _nombres(db, Hatchery, _ids(
        [p[0] for p in parametros.values()]
        + [h for (_nombre, h) in incubadoras.values()]
        + [h for (_nombre, h) in nacedoras.values()]
        + [a[0] for a in aperturas.values()]
        # `DEC-11`: la planta destino que declara el despacho de huevos, para su nombre.
        + [getattr(ev, "destination_hatchery_id", None) for ev in eventos]
    ))

    farm_ids = _ids(
        [getattr(ev, "farm_id", None) for ev in eventos]
        + [datos[1] for datos in lotes.values()]
    )
    house_ids = _ids(
        [getattr(ev, "house_id", None) for ev in eventos]
        + [datos[2] for datos in lotes.values()]
    )
    granjas = await _nombres(db, Farm, farm_ids)
    naves = await _nombres(db, House, house_ids)

    usuarios: dict[int, str] = {}
    if user_ids:
        filas = await db.execute(
            select(User.id, User.first_name, User.last_name, User.username)
            .where(User.id.in_(user_ids))
        )
        for uid, first, last, username in filas.all():
            nombre = f"{(first or '').strip()} {(last or '').strip()}".strip()
            nombre = nombre or (username or "").strip()
            if nombre:
                usuarios[uid] = nombre

    for ev in eventos:
        lot = lotes.get(getattr(ev, "lot_id", None))
        params = parametros.get(getattr(ev, "id", None))
        ev.lot_code = codigos.get(getattr(ev, "lot_id", None))
        ev.lot_bird_type = lot[3] if lot else None
        ev.registered_by_name = usuarios.get(getattr(ev, "registered_by_id", None))
        # `DEC-11` · `RR-40`: la planta destino del despacho de huevos, en lectura. Manda la
        # columna; si el despacho no la declara —el formato transitorio guardó la máquina en
        # `hatchery_params[0]`— se deduce la planta de esa incubadora. No se escribe nada.
        incub_id_despacho = params[1] if params else None
        ev.planta_destino = (
            destino_del_despacho_de_huevos(
                getattr(ev, "destination_hatchery_id", None), incub_id_despacho,
                incubadoras.get(incub_id_despacho, (None, None))[1])
            if _valor(getattr(ev, "event_type", None)) == "egg_dispatch" else None)
        ev.planta_destino_nombre = plantas.get(ev.planta_destino)

        es_planta = (
            ev.lot_bird_type == TIPO_DE_AVE_PLANTA
            or _valor(getattr(ev, "event_type", None)) in TIPOS_DE_PLANTA
        )
        if not es_planta:
            ev.farm_name = granjas.get(getattr(ev, "farm_id", None))
            ev.house_name = naves.get(getattr(ev, "house_id", None))
            continue

        apertura = aperturas.get(getattr(ev, "lot_id", None))
        planta_id, incub_id, naced_id = params or (None, None, None)
        nombre_maquina, planta_de_maquina = _maquina(incubadoras, nacedoras, incub_id, naced_id)

        farm_name = plantas.get(planta_id) or plantas.get(planta_de_maquina)
        farm_name = farm_name or granjas.get(getattr(ev, "farm_id", None))
        farm_name = farm_name or granjas.get(lot[1] if lot else None)
        farm_name = farm_name or plantas.get(apertura[0] if apertura else None)

        house_name = nombre_maquina or naves.get(getattr(ev, "house_id", None))
        if not house_name and apertura:
            house_name = _maquina(incubadoras, nacedoras, apertura[1], apertura[2])[0]

        ev.farm_name = farm_name
        ev.house_name = house_name

async def _ubicaciones(db, lotes: list) -> list[tuple]:
    """`(farm_name, house_name)` por lote, con un número fijo de consultas en lote."""
    granjas = await _nombres(db, Farm, _ids(getattr(lote, "farm_id", None) for lote in lotes))
    naves = await _nombres(db, House, _ids(getattr(lote, "house_id", None) for lote in lotes))

    aperturas: dict[int, tuple] = {}
    incubadoras: dict[int, tuple[str, int]] = {}
    nacedoras: dict[int, tuple[str, int]] = {}
    plantas: dict[int, str] = {}

    de_planta = [lote for lote in lotes
                 if _valor(getattr(lote, "bird_type", None)) == TIPO_DE_AVE_PLANTA]
    if de_planta:
        from ..cutover.models import HatcheryOpening

        filas = await db.execute(
            select(HatcheryOpening.lot_id, HatcheryOpening.hatchery_id,
                   HatcheryOpening.incubator_id, HatcheryOpening.hatcher_id)
            .where(HatcheryOpening.lot_id.in_(_ids(getattr(l, "id", None) for l in de_planta)))
        )
        aperturas = {lid: (h, i, n) for lid, h, i, n in filas.all()}
        incubadoras, nacedoras = await _maquinas(
            db,
            _ids(a[1] for a in aperturas.values()),
            _ids(a[2] for a in aperturas.values()),
        )
        plantas = await _nombres(db, Hatchery, _ids(a[0] for a in aperturas.values()))

    resultado: list[tuple] = []
    for lote in lotes:
        farm_name = granjas.get(getattr(lote, "farm_id", None))
        house_name = naves.get(getattr(lote, "house_id", None))
        apertura = aperturas.get(getattr(lote, "id", None))
        if apertura is not None:
            farm_name = farm_name or plantas.get(apertura[0])
            house_name = house_name or _maquina(
                incubadoras, nacedoras, apertura[1], apertura[2])[0]
        resultado.append((farm_name, house_name))
    return resultado


async def anotar_nombres_de_lotes(db, lotes: list) -> None:
    """Anota `farm_name` y `house_name` en cada lote.

    Un lote de planta incubadora no tiene granja ni nave: sus nombres salen de la apertura
    (`HatcheryOpening`) cuando la fila no los trae.
    """
    if not lotes:
        return

    for lote, (farm_name, house_name) in zip(lotes, await _ubicaciones(db, lotes)):
        lote.farm_name = farm_name
        lote.house_name = house_name


async def ubicacion_de_lote(db, lot) -> tuple[str | None, str | None]:
    """`(farm_name, house_name)` de **un** lote, con la misma lógica que el listado."""
    (ubicacion,) = await _ubicaciones(db, [lot])
    return ubicacion

