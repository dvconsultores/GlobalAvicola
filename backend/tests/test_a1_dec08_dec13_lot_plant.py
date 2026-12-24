"""`DEC-08` · `DEC-13` · `RR-39` — la planta incubadora como ubicación operativa del lote de
incubadora (lado **lote**, paso 1b).

La propietaria ratificó (`DEC-08`, `DEC-13`) que la **planta incubadora** (`hatcheries`) es la
ubicación operativa de un lote de incubadora, no una granja ni un galpón. La columna
`lots.hatchery_id` es **opcional**: los lotes anteriores quedan sin planta y siguen siendo
legibles, no se inventan granjas ficticias, y una empresa no asigna ni usa plantas de otra
(`BR-07`). `RR-39`: la planta solo se asigna a un lote de incubadora. El conflicto entre la
planta del evento y la del lote (`RR-38`) es el paso 2: aquí solo se **informa** de él con la
marca de lectura `hatchery_review_required`, que no guarda nada.

```
A: hat_a1 (activa) · hat_a2 (activa) · hat_apagada (baja lógica) · farm_a1/house_a1
B: hat_b1 (activa)
```

PREFIJO `DEC0813-`.
"""
from __future__ import annotations

import importlib.util
import pathlib
import uuid

import pytest
import pytest_asyncio
import sqlalchemy as sa
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.audit.models  # noqa: F401
import app.business_units.models  # noqa: F401
import app.corrections.models  # noqa: F401
import app.cutover.models  # noqa: F401
import app.lots.models  # noqa: F401
import app.operations.models  # noqa: F401
import app.review.models  # noqa: F401
from app.auth.security import create_access_token
from tests.time_reference import reference_today

pytestmark = pytest.mark.asyncio

PREFIJO = "DEC0813-"
UNIDADES = ("grandparent", "breeder", "hatchery", "broiler")


def _token(user_id: int) -> dict:
    return {"Authorization": f"Bearer {create_access_token(data={'sub': str(user_id)})}"}


@pytest_asyncio.fixture
async def esc813(test_database_url):
    """Empresa A con dos plantas activas y una dada de baja; empresa B con una activa."""
    from app.auth.models import Permission, PermissionAction, Role, User
    from app.auth.security import hash_password
    from app.business_units.models import BusinessUnit, CompanyBusinessUnit
    from app.business_units.service import conceder_unidad
    from app.masters.models import Company, Farm, Hatchery, House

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

        rol_a = Role(name=f"{PREFIJO}Lotes-{uuid.uuid4().hex[:6]}",
                     company_id=a.id, is_active=True)
        s.add(rol_a)
        await s.flush()
        for accion in (PermissionAction.CREATE, PermissionAction.UPDATE,
                       PermissionAction.READ):
            s.add(Permission(role_id=rol_a.id, module="lots", action=accion,
                             scope_type="company"))
        u_a = User(first_name="DEC0813", last_name="Lotes",
                   email=f"{PREFIJO}{uuid.uuid4().hex[:8]}@e.test",
                   username=f"{PREFIJO}u-{uuid.uuid4().hex[:6]}",
                   hashed_password=hash_password("x"), company_id=a.id,
                   role_id=rol_a.id, is_active=True)
        s.add(u_a)
        await s.flush()
        for codigo in UNIDADES:
            await conceder_unidad(s, user=u_a, company_business_unit=habilitaciones[(0, codigo)])

        farm_a1 = Farm(company_id=a.id, name=f"{PREFIJO}FA1-{uuid.uuid4().hex[:5]}")
        s.add(farm_a1)
        await s.flush()
        house_a1 = House(farm_id=farm_a1.id, name=f"{PREFIJO}HA1")
        hat_a1 = Hatchery(company_id=a.id, name=f"{PREFIJO}P1-{uuid.uuid4().hex[:5]}",
                          code=f"{PREFIJO}C1", is_active=True)
        hat_a2 = Hatchery(company_id=a.id, name=f"{PREFIJO}P2-{uuid.uuid4().hex[:5]}",
                          code=f"{PREFIJO}C2", is_active=True)
        hat_apagada = Hatchery(company_id=a.id, name=f"{PREFIJO}P3-{uuid.uuid4().hex[:5]}",
                               code=f"{PREFIJO}C3", is_active=False)
        hat_b1 = Hatchery(company_id=b.id, name=f"{PREFIJO}PB-{uuid.uuid4().hex[:5]}",
                          code=f"{PREFIJO}CB", is_active=True)
        s.add_all([house_a1, hat_a1, hat_a2, hat_apagada, hat_b1])
        await s.flush()
        await s.commit()

        d = {"url": test_database_url, "a": a.id, "b": b.id, "u_a": u_a.id,
             "farm_a1": farm_a1.id, "house_a1": house_a1.id,
             "hat_a1": hat_a1.id, "hat_a2": hat_a2.id,
             "hat_apagada": hat_apagada.id, "hat_b1": hat_b1.id}
    yield d
    async with motor.begin() as c:
        p = {"p": f"{PREFIJO}%"}
        for sql in (
            # `audit_logs.lot_id` referencia a `lots`: primero el rastro.
            "DELETE FROM audit_logs WHERE lot_id IN (SELECT id FROM lots WHERE lot_code LIKE :p)",
            "DELETE FROM hatchery_params WHERE event_id IN (SELECT id FROM operational_events"
            " WHERE lot_id IN (SELECT id FROM lots WHERE lot_code LIKE :p))",
            "DELETE FROM operational_events WHERE lot_id IN (SELECT id FROM lots WHERE lot_code LIKE :p)",
            "DELETE FROM lots WHERE lot_code LIKE :p",
            "DELETE FROM audit_logs WHERE company_id IN (SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM audit_logs WHERE user_id IN (SELECT id FROM users WHERE username LIKE :p)",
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
    await motor.dispose()


# ── Utilidades ─────────────────────────────────────────────────────────────────


async def _lote(http_client, esc, **extra):
    cuerpo = {"lot_code": f"{PREFIJO}{uuid.uuid4().hex[:10]}", "bird_type": "hatchery"}
    cuerpo.update(extra)
    return await http_client.post("/api/v1/lots", headers=_token(esc["u_a"]), json=cuerpo)


async def _cuenta_lotes(esc) -> int:
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor)() as s:
            return (await s.execute(text(
                "SELECT count(*) FROM lots WHERE company_id = :a"), {"a": esc["a"]})).scalar()
    finally:
        await motor.dispose()


async def _en_base(esc, lot_id: int, columna: str = "hatchery_id"):
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor)() as s:
            return (await s.execute(text(
                f"SELECT {columna} FROM lots WHERE id = :i"), {"i": lot_id})).scalar()
    finally:
        await motor.dispose()


async def _evento_con_planta(esc, lot_id: int, hatchery_id: int | None, *, estado: str = "REGISTERED") -> int:
    """Evento operativo del lote con su fila de parámetros de incubación en `hatchery_id`.

    Se inserta directamente —como las pruebas vecinas— porque lo que se mide es la **lectura**
    derivada de la marca, no la carga del evento (que además, desde `DEC-04`, exige la máquina
    de la planta). El tipo `INCUBATION_LOAD` es el que lleva `hatchery_params` en el dominio.
    """
    motor = create_async_engine(esc["url"])
    try:
        async with motor.begin() as c:
            fila = await c.execute(text(
                "INSERT INTO operational_events (company_id, lot_id, event_type, event_date,"
                " status, version, registered_by_id, created_at, updated_at)"
                " VALUES (:c, :l, 'INCUBATION_LOAD', :f, :e, 1, :u, now(), now()) RETURNING id"),
                {"c": esc["a"], "l": lot_id, "f": reference_today(), "e": estado,
                 "u": esc["u_a"]})
            event_id = int(fila.scalar_one())
            await c.execute(text(
                "INSERT INTO hatchery_params (event_id, hatchery_id) VALUES (:e, :h)"),
                {"e": event_id, "h": hatchery_id})
            return event_id
    finally:
        await motor.dispose()


async def _detalle(http_client, esc, lot_id: int):
    return await http_client.get(f"/api/v1/lots/{lot_id}", headers=_token(esc["u_a"]))


# ── Alta ───────────────────────────────────────────────────────────────────────


async def test_dec08_01_alta_de_lote_de_incubadora_con_planta_propia(http_client, esc813):
    """`DEC-08`: la planta de la empresa es la ubicación operativa del lote de incubadora."""
    r = await _lote(http_client, esc813, hatchery_id=esc813["hat_a1"])
    assert r.status_code == 201, r.text
    assert r.json()["hatchery_id"] == esc813["hat_a1"], r.text
    assert await _en_base(esc813, r.json()["id"]) == esc813["hat_a1"], "la planta se persistió"


async def test_dec08_02_alta_de_lote_de_incubadora_sin_planta(http_client, esc813):
    """`DEC-08`: la planta sigue siendo **opcional**; con y sin granja/galpón, como antes."""
    con_ubicacion = await _lote(http_client, esc813, farm_id=esc813["farm_a1"],
                                house_id=esc813["house_a1"])
    assert con_ubicacion.status_code == 201, con_ubicacion.text
    assert con_ubicacion.json()["hatchery_id"] is None, con_ubicacion.text

    sin_ubicacion = await _lote(http_client, esc813)
    assert sin_ubicacion.status_code == 201, sin_ubicacion.text
    assert sin_ubicacion.json()["hatchery_id"] is None, sin_ubicacion.text
    assert await _en_base(esc813, sin_ubicacion.json()["id"]) is None


async def test_dec08_03_planta_de_otra_empresa_se_rechaza(http_client, esc813):
    """`DEC-13` / `BR-07`: la planta ajena se comporta como inexistente y no deja fila."""
    antes = await _cuenta_lotes(esc813)
    r = await _lote(http_client, esc813, hatchery_id=esc813["hat_b1"])
    assert r.status_code == 400, r.text
    assert r.json().get("detail") == "Planta no encontrado", r.text
    assert r.json().get("rule") == "BR-07", r.text
    assert await _cuenta_lotes(esc813) == antes, "cero filas creadas"


async def test_dec08_04_planta_inactiva_se_rechaza(http_client, esc813):
    """`OD-21`: la baja lógica de la planta propia impide usarla como referencia nueva."""
    antes = await _cuenta_lotes(esc813)
    r = await _lote(http_client, esc813, hatchery_id=esc813["hat_apagada"])
    assert r.status_code == 400, r.text
    assert r.json().get("detail") == "Planta inactiva", r.text
    assert r.json().get("rule") == "BR-07", r.text
    assert await _cuenta_lotes(esc813) == antes, "cero filas creadas"


async def test_dec08_05_planta_en_lote_que_no_es_de_incubadora(http_client, esc813):
    """`RR-39`: la planta solo ubica lotes de incubadora; el alta se deniega antes de escribir."""
    antes = await _cuenta_lotes(esc813)
    r = await _lote(http_client, esc813, bird_type="breeder",
                    hatchery_id=esc813["hat_a1"], farm_id=esc813["farm_a1"],
                    house_id=esc813["house_a1"])
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "RR-39", r.text
    assert await _cuenta_lotes(esc813) == antes, "cero filas creadas"


# ── Edición ────────────────────────────────────────────────────────────────────


async def test_dec08_06_put_asigna_planta_a_lote_de_incubadora(http_client, esc813):
    """`DEC-08`: el lote de incubadora que nació sin planta puede recibir la suya después."""
    creado = await _lote(http_client, esc813)
    assert creado.status_code == 201, creado.text
    lote_id = creado.json()["id"]

    r = await http_client.put(f"/api/v1/lots/{lote_id}", headers=_token(esc813["u_a"]),
                              json={"hatchery_id": esc813["hat_a1"]})
    assert r.status_code == 200, r.text
    assert r.json()["hatchery_id"] == esc813["hat_a1"], r.text
    assert await _en_base(esc813, lote_id) == esc813["hat_a1"], "la planta se persistió"


async def test_dec08_07_put_con_planta_de_otra_empresa_no_cambia_el_lote(http_client, esc813):
    """`BR-07`: el `PUT` no cruza de empresa y la negativa no deja mutación parcial."""
    creado = await _lote(http_client, esc813, hatchery_id=esc813["hat_a1"])
    assert creado.status_code == 201, creado.text
    lote_id = creado.json()["id"]

    r = await http_client.put(f"/api/v1/lots/{lote_id}", headers=_token(esc813["u_a"]),
                              json={"hatchery_id": esc813["hat_b1"]})
    assert r.status_code == 400, r.text
    assert r.json().get("detail") == "Planta no encontrado", r.text
    assert r.json().get("rule") == "BR-07", r.text
    assert await _en_base(esc813, lote_id) == esc813["hat_a1"], "el lote no cambió"
    # La misma planta, propia y activa, sí entra (control: no es un «no» a todo).
    cambio = await http_client.put(f"/api/v1/lots/{lote_id}", headers=_token(esc813["u_a"]),
                                   json={"hatchery_id": esc813["hat_a2"]})
    assert cambio.status_code == 200, cambio.text
    assert await _en_base(esc813, lote_id) == esc813["hat_a2"]


async def test_dec08_08_put_con_planta_en_lote_que_no_es_de_incubadora(http_client, esc813):
    """`RR-39`: tampoco por edición se cuelga una planta de una reproductora."""
    creado = await _lote(http_client, esc813, bird_type="breeder",
                         farm_id=esc813["farm_a1"], house_id=esc813["house_a1"])
    assert creado.status_code == 201, creado.text
    lote_id = creado.json()["id"]

    r = await http_client.put(f"/api/v1/lots/{lote_id}", headers=_token(esc813["u_a"]),
                              json={"hatchery_id": esc813["hat_a1"]})
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "RR-39", r.text
    assert await _en_base(esc813, lote_id) is None, "el lote sigue sin planta"


# ── Marca de lectura ───────────────────────────────────────────────────────────


async def test_dec08_09_marca_de_revision_de_la_planta(http_client, esc813):
    """`DEC-08` / `DEC-13`: la marca del detalle sale de los eventos vigentes del lote.

    Sin eventos, con eventos en la misma planta y sin planta declarada no hay nada que
    revisar; con dos plantas distintas entre los eventos, o con un evento en planta distinta
    de la del lote, sí. Un evento anulado no cuenta: no describe la operación.
    """
    # (1) sin eventos ⇒ False
    limpio = (await _lote(http_client, esc813, hatchery_id=esc813["hat_a1"])).json()["id"]
    r = await _detalle(http_client, esc813, limpio)
    assert r.status_code == 200, r.text
    assert r.json()["hatchery_review_required"] is False, r.text

    # (2) eventos en la misma planta del lote ⇒ False
    await _evento_con_planta(esc813, limpio, esc813["hat_a1"])
    await _evento_con_planta(esc813, limpio, esc813["hat_a1"])
    r = await _detalle(http_client, esc813, limpio)
    assert r.json()["hatchery_review_required"] is False, r.text

    # (3) evento en planta distinta de la del lote ⇒ True
    otro = (await _lote(http_client, esc813, hatchery_id=esc813["hat_a1"])).json()["id"]
    await _evento_con_planta(esc813, otro, esc813["hat_a2"])
    r = await _detalle(http_client, esc813, otro)
    assert r.json()["hatchery_review_required"] is True, r.text

    # (4) dos plantas distintas entre los eventos ⇒ True
    dos = (await _lote(http_client, esc813)).json()["id"]
    await _evento_con_planta(esc813, dos, esc813["hat_a1"])
    await _evento_con_planta(esc813, dos, esc813["hat_a2"])
    r = await _detalle(http_client, esc813, dos)
    assert r.json()["hatchery_review_required"] is True, r.text

    # (5) lote sin planta y con eventos en una sola planta ⇒ False (no hay contradicción)
    una = (await _lote(http_client, esc813)).json()["id"]
    await _evento_con_planta(esc813, una, esc813["hat_a1"])
    r = await _detalle(http_client, esc813, una)
    assert r.json()["hatchery_review_required"] is False, r.text

    # (6) el evento en otra planta que está **anulado** no levanta la marca
    anulado = (await _lote(http_client, esc813, hatchery_id=esc813["hat_a1"])).json()["id"]
    await _evento_con_planta(esc813, anulado, esc813["hat_a1"])
    await _evento_con_planta(esc813, anulado, esc813["hat_a2"], estado="CANCELLED")
    r = await _detalle(http_client, esc813, anulado)
    assert r.json()["hatchery_review_required"] is False, r.text


# ── Esquema y relleno ──────────────────────────────────────────────────────────


async def test_dec08_10_columna_del_lote_existe_y_es_nula(test_database_url):
    """`DEC-08`: `lots.hatchery_id` es opcional (nula) y apunta a `hatcheries`."""
    motor = create_async_engine(test_database_url)
    try:
        async with motor.connect() as c:
            def _inspeccionar(conn):
                insp = sa.inspect(conn)
                columnas = {col["name"]: col for col in insp.get_columns("lots")}
                indices = {ix["name"] for ix in insp.get_indexes("lots")}
                ajenas = {fk["referred_table"] for fk in insp.get_foreign_keys("lots")}
                return columnas.get("hatchery_id"), indices, ajenas

            columna, indices, ajenas = await c.run_sync(_inspeccionar)
    finally:
        await motor.dispose()

    assert columna is not None, "falta lots.hatchery_id"
    assert columna["nullable"] is True, columna
    assert isinstance(columna["type"], sa.Integer), columna["type"]
    assert "hatcheries" in ajenas, "la planta del lote ha de ser una planta real"
    assert "ix_lots_hatchery_id" in indices, indices


def _modulo_de_la_migracion():
    raiz = pathlib.Path(__file__).resolve().parents[1]
    ruta = raiz / "alembic" / "versions" / "j5e6f7a8b9c0_dec08_dec13_lot_hatchery_plant.py"
    spec = importlib.util.spec_from_file_location("_migracion_dec08", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


async def test_dec08_11_relleno_copia_la_planta_solo_si_es_inequivoca(test_database_url):
    """`DEC-08`: el relleno copia la planta **única** de las aperturas y no adivina.

    `hatchery_openings` tiene hoy `uq_hatchery_openings_lot` (una apertura por lote), de modo
    que la rama «aperturas en dos plantas distintas» no se puede representar en la tabla
    real. Las tres ramas se miden ejecutando la **misma** función de la migración —no una
    copia de su SQL— sobre un par de tablas homónimas de sesión que reproducen el caso.
    """
    modulo = _modulo_de_la_migracion()
    rellenar = modulo.rellenar_planta_desde_aperturas

    motor = create_async_engine(test_database_url)
    try:
        async with motor.connect() as c:
            await c.execute(text(
                "CREATE TEMP TABLE lots (id integer PRIMARY KEY, hatchery_id integer)"))
            await c.execute(text(
                "CREATE TEMP TABLE hatchery_openings"
                " (id serial PRIMARY KEY, lot_id integer, hatchery_id integer)"))
            # 1: una sola apertura, en la planta 10 · 2: dos aperturas en plantas distintas ·
            # 3: sin aperturas · 4: ya declara planta (no se pisa).
            await c.execute(text("INSERT INTO lots (id, hatchery_id) VALUES (1, NULL)"))
            await c.execute(text("INSERT INTO lots (id, hatchery_id) VALUES (2, NULL)"))
            await c.execute(text("INSERT INTO lots (id, hatchery_id) VALUES (3, NULL)"))
            await c.execute(text("INSERT INTO lots (id, hatchery_id) VALUES (4, 20)"))
            await c.execute(text(
                "INSERT INTO hatchery_openings (lot_id, hatchery_id)"
                " VALUES (1, 10), (2, 10), (2, 11), (4, 10)"))
            await c.commit()

            rellenados = await c.run_sync(rellenar)

            filas = dict((await c.execute(text(
                "SELECT id, hatchery_id FROM lots ORDER BY id"))).all())
            await c.rollback()
    finally:
        await motor.dispose()

    assert rellenados == 1, f"un solo lote tenía planta inequívoca: {rellenados}"
    assert filas[1] == 10, f"la planta única de su apertura: {filas}"
    assert filas[2] is None, f"dos plantas distintas no se resuelven a ciegas: {filas}"
    assert filas[3] is None, f"sin aperturas no se inventa planta: {filas}"
    assert filas[4] == 20, f"una planta declarada no se pisa: {filas}"
