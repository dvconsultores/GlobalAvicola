"""`DEC-08` · `DEC-13` · `RR-38` — la planta del lote manda en los eventos de incubadora (paso 2).

La propietaria ratificó (`DEC-08`, `DEC-13`) que la **planta incubadora** es la ubicación
operativa del lote de incubadora, y el paso 1 le dio columna (`lots.hatchery_id`, `RR-39`).
Este paso gobierna lo que ocurre **al operar**:

- `RR-38`: si el lote del evento tiene planta, la planta **efectiva** de cada fila de
  `hatchery_params` —la que informa o, si la omite, la que declara su máquina desde `DEC-04`—
  ha de ser la del lote. Se rechaza antes de persistir nada, evento e hijos incluidos.
- **Herencia**: la fila que no declara planta ni la deriva de su máquina hereda la del lote.
- `BR-08` relajado **solo** para `egg_reception_hatchery` y `chick_dispatch` de un lote con
  planta: la planta es la ubicación, y no se inventa granja ni galpón. Si se informan, se
  aceptan y se conservan.
- **Cutover**: el lote migrado de incubadora nace con la planta ya resuelta de su apertura, y
  la reutilización de un lote existente la recibe solo si no declaraba ninguna.

`operational_events` no tiene columna de planta: la «planta del evento» vive en sus filas
hijas `hatchery_params.hatchery_id`, que es lo que se lee aquí.

```
A: hat_a1 (inc_a1) · hat_a2 (inc_a2) · farm_a1/house_a1
B: hat_b1 · usuario con la unidad `hatchery`
```

PREFIJO `DEC0813E-`.
"""
from __future__ import annotations

import sys
import uuid
from pathlib import Path

import pytest
import pytest_asyncio
import sqlalchemy as sa
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.audit.models  # noqa: F401
import app.business_units.models  # noqa: F401
import app.corrections.models  # noqa: F401
import app.cutover.models  # noqa: F401
import app.lots.models  # noqa: F401
import app.operations.models  # noqa: F401
import app.review.models  # noqa: F401
from app.auth.security import create_access_token
from tests.time_reference import recent_event_date

pytestmark = pytest.mark.asyncio

PREFIJO = "DEC0813E-"
#: Prefijo propio del caso de cutover (`test_dec08_21`). El `apply` crea por su cuenta lotes y
#: maestros que no llevan el prefijo de la fixture principal, y por eso tienen su propio barrido.
PREFIJO_CUTOVER = "CUT813E-"
UNIDADES = ("hatchery", "broiler", "breeder")


def _token(user_id: int) -> dict:
    return {"Authorization": f"Bearer {create_access_token(data={'sub': str(user_id)})}"}


sys.path.insert(0, str(Path(__file__).parent))
@pytest_asyncio.fixture
async def esc813e(test_database_url):
    """Empresa A con dos plantas (y una incubadora en cada una) y empresa B con una."""
    from app.auth.models import Permission, PermissionAction, Role, User
    from app.auth.security import hash_password
    from app.business_units.models import BusinessUnit, CompanyBusinessUnit
    from app.business_units.service import conceder_unidad
    from app.masters.models import Company, Farm, Hatchery, House, Incubator

    motor = create_async_engine(test_database_url)
    async with async_sessionmaker(motor, expire_on_commit=False)() as s:
        a = Company(name=f"{PREFIJO}A-{uuid.uuid4().hex[:6]}", is_active=True)
        b = Company(name=f"{PREFIJO}B-{uuid.uuid4().hex[:6]}", is_active=True)
        s.add_all([a, b])
        await s.flush()

        catalogo = {u.code: u for u in (await s.execute(sa.select(BusinessUnit))).scalars()}
        habilitaciones = {}
        for indice, empresa in enumerate((a, b)):
            for codigo in UNIDADES:
                habilitacion = CompanyBusinessUnit(
                    company_id=empresa.id, business_unit_id=catalogo[codigo].id,
                    is_enabled=True)
                s.add(habilitacion)
                habilitaciones[(indice, codigo)] = habilitacion
        await s.flush()

        usuarios = {}
        for indice, empresa in enumerate((a, b)):
            rol = Role(name=f"{PREFIJO}Op-{uuid.uuid4().hex[:6]}",
                       company_id=empresa.id, is_active=True)
            s.add(rol)
            await s.flush()
            for accion in (PermissionAction.CREATE, PermissionAction.UPDATE,
                           PermissionAction.READ):
                s.add(Permission(role_id=rol.id, module="operations", action=accion,
                                 scope_type="company"))
            usuario = User(first_name="DEC0813", last_name="Planta",
                           email=f"{PREFIJO}{uuid.uuid4().hex[:8]}@e.test",
                           username=f"{PREFIJO}u-{uuid.uuid4().hex[:6]}",
                           hashed_password=hash_password("x"), company_id=empresa.id,
                           role_id=rol.id, is_active=True)
            s.add(usuario)
            await s.flush()
            for codigo in UNIDADES:
                await conceder_unidad(
                    s, user=usuario, company_business_unit=habilitaciones[(indice, codigo)])
            usuarios[indice] = usuario

        farm_a1 = Farm(company_id=a.id, name=f"{PREFIJO}FA1-{uuid.uuid4().hex[:5]}")
        farm_b1 = Farm(company_id=b.id, name=f"{PREFIJO}FB1-{uuid.uuid4().hex[:5]}")
        s.add_all([farm_a1, farm_b1])
        await s.flush()
        house_a1 = House(farm_id=farm_a1.id, name=f"{PREFIJO}HA1")
        hat_a1 = Hatchery(company_id=a.id, name=f"{PREFIJO}P1-{uuid.uuid4().hex[:5]}",
                          code=f"{PREFIJO}C1-{uuid.uuid4().hex[:4]}", is_active=True)
        hat_a2 = Hatchery(company_id=a.id, name=f"{PREFIJO}P2-{uuid.uuid4().hex[:5]}",
                          code=f"{PREFIJO}C2-{uuid.uuid4().hex[:4]}", is_active=True)
        hat_b1 = Hatchery(company_id=b.id, name=f"{PREFIJO}PB-{uuid.uuid4().hex[:5]}",
                          code=f"{PREFIJO}CB-{uuid.uuid4().hex[:4]}", is_active=True)
        s.add_all([house_a1, hat_a1, hat_a2, hat_b1])
        await s.flush()
        inc_a1 = Incubator(hatchery_id=hat_a1.id, name=f"{PREFIJO}INC1", capacity=100_000,
                           is_active=True)
        inc_a2 = Incubator(hatchery_id=hat_a2.id, name=f"{PREFIJO}INC2", capacity=100_000,
                           is_active=True)
        inc_b1 = Incubator(hatchery_id=hat_b1.id, name=f"{PREFIJO}INCB", capacity=100_000,
                           is_active=True)
        s.add_all([inc_a1, inc_a2, inc_b1])
        await s.flush()
        await s.commit()

        datos = {"url": test_database_url, "a": a.id, "b": b.id,
                 "u_a": usuarios[0].id, "u_b": usuarios[1].id,
                 "farm_a1": farm_a1.id, "house_a1": house_a1.id,
                 "hat_a1": hat_a1.id, "hat_a2": hat_a2.id, "hat_b1": hat_b1.id,
                 "inc_a1": inc_a1.id, "inc_a2": inc_a2.id, "inc_b1": inc_b1.id}
    yield datos
    await _limpiar(motor)
    await motor.dispose()


async def _limpiar(motor) -> None:
    """Borra todo lo del prefijo, en orden de dependencias."""
    async with motor.begin() as c:
        p = {"p": f"{PREFIJO}%"}
        for sql in (
            "DELETE FROM audit_logs WHERE lot_id IN (SELECT id FROM lots WHERE lot_code LIKE :p)",
            "DELETE FROM operational_alerts WHERE company_id IN"
            " (SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM notifications WHERE company_id IN"
            " (SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM hatchery_params WHERE event_id IN (SELECT id FROM operational_events"
            " WHERE lot_id IN (SELECT id FROM lots WHERE lot_code LIKE :p))",
            "DELETE FROM bird_movements WHERE event_id IN (SELECT id FROM operational_events"
            " WHERE lot_id IN (SELECT id FROM lots WHERE lot_code LIKE :p))",
            "DELETE FROM egg_movements WHERE event_id IN (SELECT id FROM operational_events"
            " WHERE lot_id IN (SELECT id FROM lots WHERE lot_code LIKE :p))",
            "DELETE FROM egg_storage WHERE event_id IN (SELECT id FROM operational_events"
            " WHERE lot_id IN (SELECT id FROM lots WHERE lot_code LIKE :p))",
            "DELETE FROM chick_batches WHERE hatchery_lot_id IN"
            " (SELECT id FROM lots WHERE lot_code LIKE :p)"
            " OR destination_lot_id IN (SELECT id FROM lots WHERE lot_code LIKE :p)",
            "DELETE FROM egg_batches WHERE hatchery_lot_id IN"
            " (SELECT id FROM lots WHERE lot_code LIKE :p)",
            "DELETE FROM operational_events WHERE lot_id IN"
            " (SELECT id FROM lots WHERE lot_code LIKE :p)",
            "DELETE FROM lots WHERE lot_code LIKE :p",
            "DELETE FROM incubators WHERE hatchery_id IN"
            " (SELECT id FROM hatcheries WHERE name LIKE :p)",
            "DELETE FROM hatchers WHERE hatchery_id IN"
            " (SELECT id FROM hatcheries WHERE name LIKE :p)",
            "DELETE FROM audit_logs WHERE company_id IN"
            " (SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM audit_logs WHERE user_id IN"
            " (SELECT id FROM users WHERE username LIKE :p)",
            "DELETE FROM hatcheries WHERE name LIKE :p",
            "DELETE FROM houses WHERE farm_id IN (SELECT id FROM farms WHERE name LIKE :p)",
            "DELETE FROM farms WHERE name LIKE :p",
            "DELETE FROM user_business_units WHERE user_id IN"
            " (SELECT id FROM users WHERE username LIKE :p)",
            "DELETE FROM company_business_units WHERE company_id IN"
            " (SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM permissions WHERE role_id IN (SELECT id FROM roles WHERE name LIKE :p)",
            "DELETE FROM users WHERE username LIKE :p",
            "DELETE FROM roles WHERE name LIKE :p",
            "DELETE FROM companies WHERE name LIKE :p",
        ):
            await c.execute(text(sql), p)


@pytest_asyncio.fixture
async def limpieza_cut813e(test_database_url):
    """Barre lo que deja el caso de cutover: lotes, aperturas, batch y el área compartida."""
    yield
    motor = create_async_engine(test_database_url)
    try:
        await _limpiar_cutover(motor)
    finally:
        await motor.dispose()


async def _limpiar_cutover(motor) -> None:
    """Borra en orden de dependencias lo que el `apply` de incubadora siembra en el caso 21.

    El cutover no escribe solo lotes: crea `opening_balances`, `hatchery_openings`, `lot_phases`,
    su `cutover_items`/`cutover_staging_rows`/`cutover_batches` y los maestros que exige
    `preparar()`, entre ellos el área `CUT2-AREA` («CUT2 Área»). Dejar todo eso vivo no solo deja
    medio cutover huérfano: rompe a las suites que juzgan el estado global de una tabla —`test_areas`
    exige que no exista ninguna área fuera de su prefijo— según el orden en que corran.

    Se borra **solo** por los códigos propios (`CUT813E-`, el batch de esos lotes), y el área solo
    si ya nadie la cita: otras suites de cutover comparten ese mismo maestro.
    """
    from cutover_v2_fixtures import AREA as AREA_CUT2

    async with motor.begin() as c:
        lotes = [f[0] for f in (await c.execute(
            text("SELECT id FROM lots WHERE lot_code LIKE :p"),
            {"p": f"{PREFIJO_CUTOVER}%"})).all()]
        batches = [f[0] for f in (await c.execute(
            text("SELECT DISTINCT batch_id FROM cutover_items WHERE lot_id = ANY(CAST(:l AS integer[]))"),
            {"l": lotes})).all()] if lotes else []

        sentencias: list[tuple[str, dict]] = []
        if lotes:
            parametros = {"l": lotes}
            sentencias += [(sql, parametros) for sql in (
                "DELETE FROM audit_logs WHERE lot_id = ANY(CAST(:l AS integer[]))",
                "DELETE FROM opening_balance_corrections WHERE opening_id IN"
                " (SELECT id FROM opening_balances WHERE lot_id = ANY(CAST(:l AS integer[])))",
                "DELETE FROM hatchery_openings WHERE lot_id = ANY(CAST(:l AS integer[]))"
                " OR source_lot_id = ANY(CAST(:l AS integer[]))",
                "DELETE FROM lot_phases WHERE lot_id = ANY(CAST(:l AS integer[]))",
                "DELETE FROM opening_balances WHERE lot_id = ANY(CAST(:l AS integer[]))",
            )]
        if batches:
            parametros = {"b": batches, "b_txt": [str(b) for b in batches]}
            sentencias += [(sql, parametros) for sql in (
                # `cutover_items` cita al lote y al batch, y `opening_balances` cita al item:
                # el lote no se puede borrar hasta que el item desaparezca.
                "DELETE FROM audit_logs WHERE entity_type = 'cutover_batch'"
                " AND entity_id = ANY(CAST(:b_txt AS text[]))",
                "DELETE FROM cutover_staging_rows WHERE batch_id = ANY(CAST(:b AS integer[]))",
                "DELETE FROM cutover_items WHERE batch_id = ANY(CAST(:b AS integer[]))",
                "DELETE FROM cutover_batches WHERE id = ANY(CAST(:b AS integer[]))",
            )]
        if lotes:
            sentencias += [("DELETE FROM lots WHERE id = ANY(CAST(:l AS integer[]))", {"l": lotes})]
        sentencias += [(sql, {"p": f"{PREFIJO_CUTOVER}%"}) for sql in (
            "DELETE FROM incubators WHERE hatchery_id IN"
            " (SELECT id FROM hatcheries WHERE code LIKE :p)",
            "DELETE FROM hatchers WHERE hatchery_id IN"
            " (SELECT id FROM hatcheries WHERE code LIKE :p)",
            "DELETE FROM hatcheries WHERE code LIKE :p",
            # El área `CUT2` la comparten todas las suites de cutover: se borra solo si ya nadie
            # (ningún lote ni usuario) la está citando.
            "DELETE FROM areas WHERE code = :area AND NOT EXISTS"
            " (SELECT 1 FROM lots WHERE lots.area_id = areas.id)"
            " AND NOT EXISTS (SELECT 1 FROM users WHERE users.area_id = areas.id)",
        )]
        for sql, parametros in sentencias:
            if ":area" in sql:
                parametros = {**parametros, "area": AREA_CUT2}
            await c.execute(text(sql), parametros)


# ── Utilidades ─────────────────────────────────────────────────────────────────


async def _lote(esc, *, hatchery_id: int | None = None, empresa: str = "a") -> int:
    """Lote de incubadora activo de la empresa, con o sin planta declarada.

    Se siembra por ORM y no por el alta de lotes: lo que se mide aquí es la **operación**
    sobre el lote, y el alta ya tiene su propia suite (`test_a1_dec08_dec13_lot_plant.py`).
    """
    from app.masters.models import BirdTypeEnum, Lot, LotStatus

    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor, expire_on_commit=False)() as s:
            lote = Lot(company_id=esc[empresa],
                       lot_code=f"{PREFIJO}{uuid.uuid4().hex[:10]}",
                       bird_type=BirdTypeEnum.HATCHERY, status=LotStatus.ACTIVE,
                       activation_type="normal", hatchery_id=hatchery_id)
            s.add(lote)
            await s.commit()
            return lote.id
    finally:
        await motor.dispose()


async def _granja_destino(esc, empresa: str = "a") -> int:
    """Una granja destino **propia y nueva por despacho** (`DEC-06` · `RR-42`).

    El despacho de pollitos declara su granja destino, y el emparejamiento despacho↔recepción se
    hace por esa granja: no se reutiliza ninguna granja compartida, que cruzaría vínculos entre
    casos. Se siembra por ORM, como el lote, porque lo que se mide aquí es la operación.
    """
    from app.masters.models import Farm, FarmType

    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor, expire_on_commit=False)() as s:
            granja = Farm(company_id=esc[empresa],
                          name=f"{PREFIJO}FD-{uuid.uuid4().hex[:6]}",
                          farm_type=FarmType.FATTENING, is_active=True)
            s.add(granja)
            await s.commit()
            return granja.id
    finally:
        await motor.dispose()


async def _op(http_client, esc, cuerpo: dict, usuario: str = "u_a"):
    return await http_client.post("/api/v1/operations", headers=_token(esc[usuario]),
                                  json=cuerpo)


def _cuerpo(lote_id: int, tipo: str, **extra) -> dict:
    cuerpo = {"lot_id": lote_id, "event_type": tipo, "event_date": recent_event_date()}
    cuerpo.update(extra)
    return cuerpo


async def _recepcion(http_client, esc, lote_id: int, n: int = 1000, usuario: str = "u_a", **extra):
    """Recepción de huevos fértiles en incubadora (con o sin granja/galpón, según el caso)."""
    return await _op(http_client, esc, _cuerpo(
        lote_id, "egg_reception_hatchery",
        egg_storage_records=[{"eggs_received": n, "arrival_date": recent_event_date()}],
        egg_movements=[{"egg_type": "fertile", "quantity": n}], **extra), usuario=usuario)


async def _carga(http_client, esc, lote_id: int, incubadora: int, n: int = 100, **extra):
    return await _op(http_client, esc, _cuerpo(
        lote_id, "incubation_load",
        hatchery_params=[{"incubator_id": incubadora, "quantity_loaded": n}], **extra))


async def _en_base(esc, sql: str, **params):
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor)() as s:
            return (await s.execute(text(sql), params)).scalar()
    finally:
        await motor.dispose()


async def _eventos_del_lote(esc, lote_id: int) -> int:
    return int(await _en_base(
        esc, "SELECT count(*) FROM operational_events WHERE lot_id = :l", l=lote_id))


async def _filas_de_parametros(esc, lote_id: int) -> list[tuple]:
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor)() as s:
            filas = (await s.execute(text(
                "SELECT hp.hatchery_id, hp.incubator_id, hp.hatcher_id, hp.quantity_loaded"
                " FROM hatchery_params hp"
                " JOIN operational_events oe ON oe.id = hp.event_id"
                " WHERE oe.lot_id = :l ORDER BY hp.id"), {"l": lote_id})).all()
            return [tuple(f) for f in filas]
    finally:
        await motor.dispose()


# ── RR-38: la planta del evento ha de ser la del lote ─────────────────────────


async def test_dec08_12_carga_con_maquina_de_otra_planta_es_rr38_y_no_persiste_nada(
        http_client, esc813e):
    """`RR-38`: lote en la planta A y carga con la incubadora de la planta B ⇒ rechazo limpio.

    La planta del evento se lee de forma **efectiva**: la fila no informa planta, la deriva de
    su máquina (`DEC-04`), y esa máquina es de otra planta que la del lote. Ni el evento ni sus
    filas hijas se escriben.
    """
    lote = await _lote(esc813e, hatchery_id=esc813e["hat_a1"])
    assert (await _recepcion(http_client, esc813e, lote)).status_code == 201, "saldo fértil"

    r = await _carga(http_client, esc813e, lote, esc813e["inc_a2"])
    assert r.status_code == 400, r.text
    assert r.json().get("detail") == "La planta del evento no coincide con la planta del lote", r.text
    assert r.json().get("rule") == "RR-38", r.text

    assert await _eventos_del_lote(esc813e, lote) == 1, "solo la recepción previa: no queda la carga"
    assert await _filas_de_parametros(esc813e, lote) == [], "ni una fila hija de la carga rechazada"


async def test_dec08_13_carga_en_la_planta_del_lote_se_persiste_con_su_planta(
        http_client, esc813e):
    """`RR-38` (control): la misma carga con la máquina de la planta del lote entra y la declara."""
    lote = await _lote(esc813e, hatchery_id=esc813e["hat_a1"])
    assert (await _recepcion(http_client, esc813e, lote)).status_code == 201

    r = await _carga(http_client, esc813e, lote, esc813e["inc_a1"])
    assert r.status_code == 201, r.text
    assert await _filas_de_parametros(esc813e, lote) == [
        (esc813e["hat_a1"], esc813e["inc_a1"], None, 100)], "la planta derivada de la máquina"


async def test_dec08_14_lote_sin_planta_acepta_cualquier_planta_como_hoy(http_client, esc813e):
    """`RR-38` no aplica sin planta en el lote: no hay dos datos que puedan contradecirse."""
    en_a1 = await _lote(esc813e)
    en_a2 = await _lote(esc813e)
    # Sin planta en el lote, la recepción sigue pidiendo granja y galpón (`BR-08` estricto).
    ubicacion = {"farm_id": esc813e["farm_a1"], "house_id": esc813e["house_a1"]}
    assert (await _recepcion(http_client, esc813e, en_a1, **ubicacion)).status_code == 201
    assert (await _recepcion(http_client, esc813e, en_a2, **ubicacion)).status_code == 201

    assert (await _carga(http_client, esc813e, en_a1, esc813e["inc_a1"])).status_code == 201
    assert (await _carga(http_client, esc813e, en_a2, esc813e["inc_a2"])).status_code == 201

    assert await _filas_de_parametros(esc813e, en_a1) == [
        (esc813e["hat_a1"], esc813e["inc_a1"], None, 100)]
    assert await _filas_de_parametros(esc813e, en_a2) == [
        (esc813e["hat_a2"], esc813e["inc_a2"], None, 100)]


async def test_dec08_14b_carga_que_informa_planta_ajena_al_lote_es_rr38(http_client, esc813e):
    """`RR-38` con la planta **informada** en la fila, no derivada de la máquina."""
    lote = await _lote(esc813e, hatchery_id=esc813e["hat_a1"])
    assert (await _recepcion(http_client, esc813e, lote)).status_code == 201

    r = await _op(http_client, esc813e, _cuerpo(
        lote, "incubation_load",
        hatchery_params=[{"hatchery_id": esc813e["hat_a2"], "incubator_id": esc813e["inc_a2"],
                          "quantity_loaded": 100}]))
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "RR-38", r.text
    assert await _filas_de_parametros(esc813e, lote) == []


# ── Herencia de la planta del lote ────────────────────────────────────────────


async def test_dec08_15_fila_sin_planta_ni_maquina_hereda_la_del_lote(http_client, esc813e):
    """`DEC-08`: la fila que no declara planta ni la deriva de su máquina hereda la del lote.

    `hatchery_inspection` es el tipo legítimo que admite `hatchery_params` **sin máquina**
    (`RR-37` solo obliga en la carga y en la transferencia): con la temperatura como contenido
    de la inspección, la fila no trae planta ni incubadora ni nacedora, y se persiste con la
    planta del lote. Sobre un lote sin planta la fila queda sin planta, como antes.
    """
    con_planta = await _lote(esc813e, hatchery_id=esc813e["hat_a2"])
    r = await _op(http_client, esc813e, _cuerpo(
        con_planta, "hatchery_inspection", hatchery_params=[{"temperature": 37.5}]))
    assert r.status_code == 201, r.text
    assert await _filas_de_parametros(esc813e, con_planta) == [
        (esc813e["hat_a2"], None, None, None)], "hereda la planta del lote"

    sin_planta = await _lote(esc813e)
    r = await _op(http_client, esc813e, _cuerpo(
        sin_planta, "hatchery_inspection", hatchery_params=[{"temperature": 37.5}]))
    assert r.status_code == 201, r.text
    assert await _filas_de_parametros(esc813e, sin_planta) == [
        (None, None, None, None)], "sin planta en el lote no se inventa ninguna"


async def test_dec08_15b_no_se_pisa_la_planta_ya_informada(http_client, esc813e):
    """La herencia solo rellena el hueco: una planta informada y coincidente se conserva."""
    lote = await _lote(esc813e, hatchery_id=esc813e["hat_a1"])
    r = await _op(http_client, esc813e, _cuerpo(
        lote, "hatchery_inspection",
        hatchery_params=[{"hatchery_id": esc813e["hat_a1"], "temperature": 37.5}]))
    assert r.status_code == 201, r.text
    assert await _filas_de_parametros(esc813e, lote) == [
        (esc813e["hat_a1"], None, None, None)]


async def _nacedora(esc, hatchery_id: int) -> int:
    """Nacedora de la planta indicada (maestro propio, con el prefijo de la suite)."""
    from app.masters.models import Hatcher

    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor, expire_on_commit=False)() as s:
            nacedora = Hatcher(hatchery_id=hatchery_id,
                               name=f"{PREFIJO}N-{uuid.uuid4().hex[:6]}",
                               capacity=100_000, is_active=True)
            s.add(nacedora)
            await s.commit()
            return nacedora.id
    finally:
        await motor.dispose()


async def test_dec08_16_transferencia_a_nacedora_de_otra_planta_es_rr38(http_client, esc813e):
    """`RR-38` con la planta derivada de la **nacedora**, no de la incubadora.

    La planta efectiva de la fila también se deriva de la nacedora (`DEC-04`): una
    transferencia a la nacedora de otra planta choca con la planta del lote y no persiste nada;
    la nacedora de la planta del lote entra y la fila declara esa planta.
    """
    lote = await _lote(esc813e, hatchery_id=esc813e["hat_a1"])
    assert (await _recepcion(http_client, esc813e, lote)).status_code == 201, "saldo fértil"
    ajena = await _nacedora(esc813e, esc813e["hat_a2"])

    r = await _op(http_client, esc813e, _cuerpo(
        lote, "transfer_to_hatcher",
        hatchery_params=[{"hatcher_id": ajena, "quantity_transferred": 50}]))
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "RR-38", r.text
    assert r.json().get("detail") == "La planta del evento no coincide con la planta del lote", r.text
    assert await _filas_de_parametros(esc813e, lote) == [], "ni una fila de la transferencia rechazada"
    assert await _eventos_del_lote(esc813e, lote) == 1, "solo la recepción previa"

    propia = await _nacedora(esc813e, esc813e["hat_a1"])
    r = await _op(http_client, esc813e, _cuerpo(
        lote, "transfer_to_hatcher",
        hatchery_params=[{"hatcher_id": propia, "quantity_transferred": 50}]))
    assert r.status_code == 201, r.text
    assert await _filas_de_parametros(esc813e, lote) == [
        (esc813e["hat_a1"], None, propia, None)], "la planta derivada de la nacedora propia"


# ── `BR-08` relajado por la planta del lote (`DEC-08` / `DEC-13`) ─────────────


async def test_dec08_17_despacho_de_pollitos_en_lote_con_planta_sin_granja_ni_galpon(
        http_client, esc813e):
    """`DEC-08` / `DEC-13`: el despacho de pollitos de un lote con planta no inventa ubicación.

    La planta es la ubicación operativa del lote: `chick_dispatch` entra sin `farm_id` ni
    `house_id` cuando el lote declara planta, y en el mismo despacho sobre un lote **sin**
    planta `BR-08` sigue siendo estricto. La granja **destino** del despacho (`DEC-06` ·
    `RR-42`) es otra cosa y sí se declara: la exime de ubicación la planta, no de destino.
    """
    lote = await _lote(esc813e, hatchery_id=esc813e["hat_a1"])
    assert (await _recepcion(http_client, esc813e, lote)).status_code == 201, "saldo fértil"
    assert (await _carga(http_client, esc813e, lote, esc813e["inc_a1"])).status_code == 201, "carga"
    nacimiento = await _op(http_client, esc813e, _cuerpo(
        lote, "birth_registration", bird_movements=[{"sex": "mixed", "quantity": 80}],
        chicks_healthy=80, chicks_weak=0))
    assert nacimiento.status_code == 201, nacimiento.text

    r = await _op(http_client, esc813e, _cuerpo(
        lote, "chick_dispatch", bird_movements=[{"sex": "mixed", "quantity": 50}],
        destination_farm_id=await _granja_destino(esc813e)))
    assert r.status_code == 201, r.text
    assert (r.json().get("farm_id"), r.json().get("house_id")) == (None, None), r.text

    sin_planta = await _lote(esc813e)
    assert (await _op(http_client, esc813e, _cuerpo(
        sin_planta, "birth_registration", bird_movements=[{"sex": "mixed", "quantity": 80}],
        chicks_healthy=80, chicks_weak=0))).status_code == 201, "nacimiento sin planta"
    r = await _op(http_client, esc813e, _cuerpo(
        sin_planta, "chick_dispatch", bird_movements=[{"sex": "mixed", "quantity": 50}]))
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "BR-08", r.text
    assert r.json().get("detail") == (
        "El evento 'chick_dispatch' requiere una granja asignada"), r.text


async def test_dec08_18_recepcion_en_lote_sin_planta_sigue_exigiendo_granja(
        http_client, esc813e):
    """Sin planta en el lote no hay ubicación que la sustituya: `BR-08` intacto y con su mensaje."""
    sin_planta = await _lote(esc813e)
    r = await _recepcion(http_client, esc813e, sin_planta)
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "BR-08", r.text
    assert r.json().get("detail") == (
        "El evento 'egg_reception_hatchery' requiere una granja asignada"), r.text
    assert await _eventos_del_lote(esc813e, sin_planta) == 0, "no queda evento rechazado"

    # Con la granja y el galpón informados, la misma recepción entra como hoy.
    r = await _recepcion(http_client, esc813e, sin_planta,
                         farm_id=esc813e["farm_a1"], house_id=esc813e["house_a1"])
    assert r.status_code == 201, r.text


# ── Edición: reevaluación de `BR-08` sobre el candidato ───────────────────────


async def _put(http_client, esc, evento_id: int, cuerpo: dict, usuario: str = "u_a"):
    return await http_client.put(f"/api/v1/operations/{evento_id}",
                                 headers=_token(esc[usuario]), json=cuerpo)


async def test_dec08_19_put_que_quita_la_granja_se_acepta_con_planta_y_se_rechaza_sin_ella(
        http_client, esc813e):
    """`DEC-08` / `DEC-13`: editar la ubicación se juzga contra la planta del lote del evento.

    La recepción de un lote con planta puede quedarse sin granja ni galpón en el `PUT`; la
    misma edición en un lote sin planta choca con `BR-08` y no toca nada.
    """
    con_planta = await _lote(esc813e, hatchery_id=esc813e["hat_a1"])
    recepcion = await _recepcion(http_client, esc813e, con_planta,
                                 farm_id=esc813e["farm_a1"], house_id=esc813e["house_a1"])
    assert recepcion.status_code == 201, recepcion.text
    r = await _put(http_client, esc813e, recepcion.json()["id"],
                   {"farm_id": None, "house_id": None})
    assert r.status_code == 200, r.text
    assert (r.json().get("farm_id"), r.json().get("house_id")) == (None, None), r.text

    sin_planta = await _lote(esc813e)
    recepcion = await _recepcion(http_client, esc813e, sin_planta,
                                 farm_id=esc813e["farm_a1"], house_id=esc813e["house_a1"])
    assert recepcion.status_code == 201, recepcion.text
    evento_id = recepcion.json()["id"]
    r = await _put(http_client, esc813e, evento_id, {"farm_id": None, "house_id": None})
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "BR-08", r.text
    assert r.json().get("detail") == (
        "El evento 'egg_reception_hatchery' requiere una granja asignada"), r.text
    assert int(await _en_base(
        esc813e, "SELECT count(*) FROM operational_events WHERE id = :e AND farm_id IS NOT NULL"
                 " AND house_id IS NOT NULL", e=evento_id)) == 1, "la edición rechazada no cambia nada"


async def test_dec08_20_evento_historico_con_filas_en_otra_planta_se_sigue_editando(
        http_client, esc813e):
    """`RR-38` no es retroactivo: la regla mira lo que se informa al operar, no lo ya guardado.

    Un evento con filas `hatchery_params` de **otra** planta que la que hoy declara su lote
    —el lote recibió la planta después— se edita en sus observaciones sin ser rejuzgado.
    """
    lote = await _lote(esc813e)
    assert (await _recepcion(http_client, esc813e, lote,
                             farm_id=esc813e["farm_a1"], house_id=esc813e["house_a1"])).status_code == 201
    carga = await _carga(http_client, esc813e, lote, esc813e["inc_a2"])
    assert carga.status_code == 201, carga.text
    assert await _filas_de_parametros(esc813e, lote) == [
        (esc813e["hat_a2"], esc813e["inc_a2"], None, 100)]

    await _asignar_planta_por_sql(esc813e, lote, esc813e["hat_a1"])

    r = await _put(http_client, esc813e, carga.json()["id"],
                   {"observations": "revisión posterior de la planta del lote"})
    assert r.status_code == 200, r.text
    assert await _filas_de_parametros(esc813e, lote) == [
        (esc813e["hat_a2"], esc813e["inc_a2"], None, 100)], "las filas históricas no se reescriben"

    # Control: un evento NUEVO del mismo lote sigue chocando con la planta del lote.
    r = await _carga(http_client, esc813e, lote, esc813e["inc_a2"], n=10)
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "RR-38", r.text


async def _asignar_planta_por_sql(esc, lote_id: int, hatchery_id: int) -> None:
    motor = create_async_engine(esc["url"])
    try:
        async with motor.begin() as c:
            await c.execute(text("UPDATE lots SET hatchery_id = :h WHERE id = :l"),
                            {"h": hatchery_id, "l": lote_id})
    finally:
        await motor.dispose()


# ── Cutover: la planta viaja con la apertura ──────────────────────────────────


async def test_dec08_21_cutover_hereda_la_planta_de_la_apertura_y_no_pisa_la_declarada(
        http_client, auth_headers, seeded_ids, limpieza_cut813e):
    """`DEC-08` / `DEC-13`: el lote migrado de incubadora nace con la planta de su apertura.

    - creación: el lote `MIGRATED` recibe la planta de la fila (`hatchery_code` → `refs`);
    - `REUSE` de un lote **sin** planta: la recibe;
    - `REUSE` de un lote que **ya** declaraba otra planta: no se pisa.
    """
    from cutover_v2_fixtures import (aplicar, aprobar, corte, crear_batch, fila_incubadora,
                                     headers_aprobador, items_por_referencia, preparar, subir,
                                     xlsx_v2)

    import app.database as database
    from app.masters.models import BirdTypeEnum, Hatchery, Lot, LotStatus

    ids = await preparar(seeded_ids)
    empresa = seeded_ids["company_id"]
    marca = uuid.uuid4().hex[:8]

    async with database.async_session() as s:
        # Prefijo propio `CUT813E-`: el barrido de la fixture principal solo conoce el prefijo
        # `DEC0813E-`; lo que se crea aquí —y lo que crea el `apply`— lo limpia `limpieza_cut813e`.
        ajena = Hatchery(company_id=empresa, name=f"CUT813E-PX-{marca}",
                         code=f"CUT813E-CX-{marca}", is_active=True)
        s.add(ajena)
        await s.flush()
        sin_planta = Lot(company_id=empresa, lot_code=f"CUT813E-SIN-{marca}",
                         bird_type=BirdTypeEnum.HATCHERY, status=LotStatus.ACTIVE,
                         activation_type="normal")
        con_planta = Lot(company_id=empresa, lot_code=f"CUT813E-CON-{marca}",
                         bird_type=BirdTypeEnum.HATCHERY, status=LotStatus.ACTIVE,
                         activation_type="normal", hatchery_id=ajena.id)
        s.add_all([sin_planta, con_planta])
        await s.flush()
        lotes_previos = {"sin": sin_planta.id, "con": con_planta.id, "ajena": ajena.id,
                         "codigos": (sin_planta.lot_code, con_planta.lot_code)}
        await s.commit()

    ref_nuevo, ref_sin, ref_con = f"CUT813E-N-{marca}", f"CUT813E-RS-{marca}", f"CUT813E-RC-{marca}"
    batch_id = await crear_batch(http_client, auth_headers, "hatchery", corte(95))
    filas = [fila_incubadora(ref_nuevo),
             fila_incubadora(ref_sin, existing_lot_code=lotes_previos["codigos"][0]),
             fila_incubadora(ref_con, existing_lot_code=lotes_previos["codigos"][1])]
    r = await subir(http_client, auth_headers, batch_id,
                    xlsx_v2("hatchery", filas, company_id=empresa))
    assert r.status_code == 200, r.text
    validacion = (await http_client.get(f"/api/v1/cutover-batches/{batch_id}/validation",
                                        headers=auth_headers)).json()
    assert validacion["invalid_rows"] == 0, validacion["errors"]
    await aprobar(http_client, auth_headers, headers_aprobador(seeded_ids), batch_id)
    r = await aplicar(http_client, auth_headers, batch_id)
    assert r.status_code == 200, r.text
    lotes = await items_por_referencia(http_client, auth_headers, batch_id)

    async with database.async_session() as s:
        plantas = {lote_id: (await s.execute(
            select(Lot.hatchery_id).where(Lot.id == lote_id))).scalar_one()
            for lote_id in (lotes[ref_nuevo], lotes[ref_sin], lotes_previos["con"])}

    assert plantas[lotes[ref_nuevo]] == ids["hatchery_id"], "el lote migrado nace con su planta"
    assert plantas[lotes[ref_sin]] == ids["hatchery_id"], "el REUSE sin planta la recibe"
    assert lotes[ref_sin] == lotes_previos["sin"], "el REUSE no duplica el lote"
    assert plantas[lotes_previos["con"]] == lotes_previos["ajena"], (
        "una planta ya declarada en el lote reutilizado no se pisa")


# ── Aislamiento entre empresas (`BR-07`) ──────────────────────────────────────


async def test_dec08_22_empresa_ajena_no_opera_el_lote_con_planta_ajeno(http_client, esc813e):
    """`DEC-08` no abre la puerta al lote ajeno: la planta del lote se lee **acotada** a la empresa.

    Un usuario de B sobre el lote con planta de A sigue recibiendo `BR-07` («Lote no
    encontrado»), sin fila nueva ni evento; la empresa dueña registra el mismo evento.
    """
    lote = await _lote(esc813e, hatchery_id=esc813e["hat_a1"])

    r = await _recepcion(http_client, esc813e, lote, usuario="u_b")
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "BR-07", r.text
    assert r.json().get("detail") == "Lote no encontrado", r.text
    assert await _eventos_del_lote(esc813e, lote) == 0, "el evento ajeno no se persiste"

    assert (await _recepcion(http_client, esc813e, lote)).status_code == 201, "la dueña sí"


# ── Edición: reasignar el evento a otro lote (`RR-38`) ────────────────────────


async def test_dec08_23_put_que_cambia_el_lote_a_otra_planta_se_rechaza_con_rr38(
        http_client, esc813e):
    """`DEC-08` / `DEC-13` · `RR-38`: reasignar el evento a un lote de **otra** planta se rechaza.

    El contrato de `PUT` no transporta las filas de `hatchery_params`: la planta del evento son
    las filas ya persistidas. Cambiar el lote del evento por uno de otra planta deja la
    contradicción que `RR-38` prohíbe, y se denuncia antes de escribir: el lote del evento no
    cambia en la base. El control positivo —lote destino de la **misma** planta— entra: la
    regla mira la planta, no el cambio de lote en sí.
    """
    origen = await _lote(esc813e, hatchery_id=esc813e["hat_a1"])
    assert (await _recepcion(http_client, esc813e, origen)).status_code == 201, "saldo fértil"
    carga = await _carga(http_client, esc813e, origen, esc813e["inc_a1"])
    assert carga.status_code == 201, carga.text
    evento_id = carga.json()["id"]
    assert await _filas_de_parametros(esc813e, origen) == [
        (esc813e["hat_a1"], esc813e["inc_a1"], None, 100)], "la planta del evento, persistida"

    ajena = await _lote(esc813e, hatchery_id=esc813e["hat_a2"])
    r = await _put(http_client, esc813e, evento_id, {"lot_id": ajena})
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "RR-38", r.text
    assert r.json().get("detail") == (
        "La planta del evento no coincide con la planta del lote"), r.text
    assert int(await _en_base(
        esc813e, "SELECT lot_id FROM operational_events WHERE id = :e", e=evento_id)) == origen, (
        "el evento rechazado sigue en su lote")

    # Control positivo: el lote destino de la misma planta recibe el evento. Se le da saldo de
    # huevo fértil para que la reasignación no choque con `BR-03` (la salida se valida en el
    # destino como un alta) y la única regla en juego sea `RR-38`.
    propia = await _lote(esc813e, hatchery_id=esc813e["hat_a1"])
    assert (await _recepcion(http_client, esc813e, propia)).status_code == 201, "saldo del destino"
    r = await _put(http_client, esc813e, evento_id, {"lot_id": propia})
    assert r.status_code == 200, r.text
    assert int(await _en_base(
        esc813e, "SELECT lot_id FROM operational_events WHERE id = :e", e=evento_id)) == propia


# ── `BR-08`: el relajo está acotado a los dos eventos de incubadora ───────────


async def test_dec08_24_el_relajo_de_br08_no_alcanza_a_otros_eventos_de_un_lote_con_planta(
        http_client, esc813e):
    """`DEC-08` / `DEC-13`: el relajo de `BR-08` vale solo para `egg_reception_hatchery` y
    `chick_dispatch`.

    Un lote de incubadora con planta y sin granja ni galpón no abre `BR-08` a cualquier evento:
    el despacho de huevos —que no está en `EVENTOS_UBICADOS_POR_LA_PLANTA_DEL_LOTE`— sigue
    exigiendo granja y galpón, con su mensaje de siempre. El validador, llamado de frente,
    confirma la frontera: con el mismo lote con planta y la misma ubicación ausente, el rechazo
    cae en `egg_dispatch` y no en `egg_reception_hatchery`.
    """
    from app.operations.validators import BusinessRuleViolation, validate_farm_house

    lote = await _lote(esc813e, hatchery_id=esc813e["hat_a1"])
    r = await _op(http_client, esc813e, _cuerpo(
        lote, "egg_dispatch", egg_movements=[{"egg_type": "fertile", "quantity": 10}]))
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "BR-08", r.text
    assert r.json().get("detail") == (
        "El evento 'egg_dispatch' requiere una granja asignada"), r.text
    assert await _eventos_del_lote(esc813e, lote) == 0, "no queda evento rechazado"

    with pytest.raises(BusinessRuleViolation) as rechazo:
        await validate_farm_house("egg_dispatch", None, None, lote_con_planta=True)
    assert rechazo.value.rule_id == "BR-08", str(rechazo.value)
    assert rechazo.value.message == (
        "El evento 'egg_dispatch' requiere una granja asignada"), str(rechazo.value)
    await validate_farm_house("egg_reception_hatchery", None, None, lote_con_planta=True)



