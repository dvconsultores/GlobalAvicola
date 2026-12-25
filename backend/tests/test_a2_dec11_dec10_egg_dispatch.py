"""`DEC-11` · `DEC-10` · `RR-40` · `RR-41` — el despacho de huevos declara su destino (parte 1).

La propietaria ratificó (`DEC-11`, `DEC-10`) que el **despacho de huevos** ha de decir a dónde
va: una planta incubadora, la máquina que lo recibe o una granja. Lo que se gobierna al operar:

- `BR-07`: la planta destino declarada ha de ser de la **empresa efectiva** del evento y estar
  activa; si además se informa la máquina y la planta, la máquina ha de ser de esa planta.
- `RR-40`: sin planta, sin máquina ni granja destino, el despacho no existe.
- `RR-41`: despachar a una planta incubadora exige transporte.
- El orden de las reglas importa: el tipo de huevo, la planta, la coherencia máquina/planta,
  `RR-40`, `RR-41` y solo entonces el saldo (`BR-02`). Cuando una rechaza, **no se persiste
  nada**: ni el evento ni sus filas hijas.

El formato **transitorio** —`hatchery_params[0].incubator_id` sin planta declarada— sigue
aceptándose y la planta se **deriva** de la máquina, en la columna (al guardar) y en la lectura
(`GET /api/v1/operations/{id}`), sin escribir nada en la base al leer.

La segunda parte mide lo que la migración **no** hace y lo que **no** es retroactivo: el despacho
histórico guardado sin planta en la columna se sigue leyendo por su máquina sin reescribirlo
(`test_dec11_06`), la migración no rellena filas (`test_dec11_08`), el `PUT` no reevalúa `RR-40`
ni `RR-41` (`test_dec10_06`) y el emparejamiento por `destination_farm_id` sigue intacto
(`test_dec10_07`).

```
A: hat_a1 (inc_a1) · hat_a2 (inc_a2) · hat_a_off (inactiva) · farm_origen/house_origen
   farm_dest (destino sin recepciones) · tr_a · lote de reproductora con saldo fértil
B: hat_b · tr_b
```

PREFIJO `DEC1110E-`.
"""
from __future__ import annotations

import pathlib
import sys
import uuid
from pathlib import Path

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
from tests.time_reference import iso_days_ago, lot_start_date, recent_event_date

pytestmark = pytest.mark.asyncio

PREFIJO = "DEC1110E-"
UNIDADES = ("hatchery", "breeder")
#: Huevos que despacha cada caso con éxito.
CANTIDAD = 10
#: Saldo fértil que se siembra en el lote de origen: holgado para todo el archivo.
SALDO = 1000
OPS = "/api/v1/operations"


def _token(user_id: int) -> dict:
    return {"Authorization": f"Bearer {create_access_token(data={'sub': str(user_id)})}"}


sys.path.insert(0, str(Path(__file__).parent))
@pytest_asyncio.fixture
async def esc1110e(http_client, test_database_url):
    """Empresa A con dos plantas activas (una incubadora en cada una) y una inactiva; B con una.

    El lote de origen es una **reproductora** de A con granja y galpón propios y saldo de huevos
    fértiles: el despacho de huevos parte de él en todos los casos.
    """
    from app.auth.models import Permission, PermissionAction, Role, User
    from app.auth.security import hash_password
    from app.business_units.models import BusinessUnit, CompanyBusinessUnit
    from app.business_units.service import conceder_unidad
    from app.masters.models import (
        BirdTypeEnum, Company, Farm, Hatchery, House, Incubator, Lot, LotStatus, Transport,
    )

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
            usuario = User(first_name="DEC1110", last_name="Despacho",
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

        farm_origen = Farm(company_id=a.id, name=f"{PREFIJO}FORI-{uuid.uuid4().hex[:5]}")
        farm_dest = Farm(company_id=a.id, name=f"{PREFIJO}FDES-{uuid.uuid4().hex[:5]}")
        s.add_all([farm_origen, farm_dest])
        await s.flush()
        house_origen = House(farm_id=farm_origen.id, name=f"{PREFIJO}HO-{uuid.uuid4().hex[:5]}")

        hat_a1 = Hatchery(company_id=a.id, name=f"{PREFIJO}P1-{uuid.uuid4().hex[:5]}",
                          code=f"{PREFIJO}C1-{uuid.uuid4().hex[:4]}", is_active=True)
        hat_a2 = Hatchery(company_id=a.id, name=f"{PREFIJO}P2-{uuid.uuid4().hex[:5]}",
                          code=f"{PREFIJO}C2-{uuid.uuid4().hex[:4]}", is_active=True)
        hat_a_off = Hatchery(company_id=a.id, name=f"{PREFIJO}POFF-{uuid.uuid4().hex[:5]}",
                             code=f"{PREFIJO}COFF-{uuid.uuid4().hex[:4]}", is_active=False)
        hat_b = Hatchery(company_id=b.id, name=f"{PREFIJO}PB-{uuid.uuid4().hex[:5]}",
                         code=f"{PREFIJO}CB-{uuid.uuid4().hex[:4]}", is_active=True)
        s.add_all([house_origen, hat_a1, hat_a2, hat_a_off, hat_b])
        await s.flush()

        inc_a1 = Incubator(hatchery_id=hat_a1.id, name=f"{PREFIJO}INC1", capacity=100_000,
                           is_active=True)
        inc_a2 = Incubator(hatchery_id=hat_a2.id, name=f"{PREFIJO}INC2", capacity=100_000,
                           is_active=True)
        tr_a = Transport(company_id=a.id, name=f"{PREFIJO}TA", plate=f"{PREFIJO}TA-{uuid.uuid4().hex[:4]}",
                         is_active=True)
        tr_b = Transport(company_id=b.id, name=f"{PREFIJO}TB", plate=f"{PREFIJO}TB-{uuid.uuid4().hex[:4]}",
                         is_active=True)
        s.add_all([inc_a1, inc_a2, tr_a, tr_b])
        await s.flush()

        lote = Lot(company_id=a.id, lot_code=f"{PREFIJO}L-{uuid.uuid4().hex[:8]}",
                   bird_type=BirdTypeEnum.BREEDER, status=LotStatus.ACTIVE,
                   activation_type="normal", farm_id=farm_origen.id, house_id=house_origen.id,
                   start_date=lot_start_date())
        s.add(lote)
        await s.flush()
        await s.commit()

        datos = {"url": test_database_url, "a": a.id, "b": b.id,
                 "u_a": usuarios[0].id, "u_b": usuarios[1].id,
                 "farm_origen": farm_origen.id, "house_origen": house_origen.id,
                 "farm_dest": farm_dest.id, "lote": lote.id,
                 "hat_a1": hat_a1.id, "hat_a2": hat_a2.id,
                 "hat_a_off": hat_a_off.id, "hat_b": hat_b.id,
                 "hat_a1_nombre": hat_a1.name,
                 "inc_a1": inc_a1.id, "inc_a2": inc_a2.id,
                 "tr_a": tr_a.id, "tr_b": tr_b.id}

    # Saldo fértil del lote de origen (`BR-02`): una recolección previa por el alta real.
    saldo = await http_client.post(OPS, headers=_token(datos["u_a"]), json={
        "lot_id": datos["lote"], "farm_id": datos["farm_origen"],
        "house_id": datos["house_origen"], "event_type": "egg_collection",
        "event_date": recent_event_date(),
        "egg_movements": [{"egg_type": "fertile", "quantity": SALDO}],
    })
    assert saldo.status_code == 201, saldo.text
    #: `RR-40` y `RR-41` son del **despacho**: la recolección del escenario no las responde.
    datos["saldo_regla"] = saldo.json().get("rule")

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
            "DELETE FROM transports WHERE company_id IN"
            " (SELECT id FROM companies WHERE name LIKE :p)",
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


# ── Utilidades ─────────────────────────────────────────────────────────────────


async def _despachar(http_client, esc, **extra):
    """Alta de un `egg_dispatch` desde el lote de origen, con el destino que indique el caso.

    Granja y galpón del lote viajan siempre en el cuerpo: sin ellos y con un lote sin planta el
    rechazo sería `BR-08` antes que `RR-40`, y lo que se mide aquí es el destino del despacho.
    """
    cuerpo = {"lot_id": esc["lote"], "farm_id": esc["farm_origen"],
              "house_id": esc["house_origen"], "event_type": "egg_dispatch",
              "event_date": recent_event_date(),
              "egg_movements": [{"egg_type": "fertile", "quantity": CANTIDAD}]}
    cuerpo.update(extra)
    return await http_client.post(OPS, headers=_token(esc["u_a"]), json=cuerpo)


async def _en_base(esc, sql: str, **params):
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor)() as s:
            return (await s.execute(text(sql), params)).scalar()
    finally:
        await motor.dispose()


async def _ejecutar(esc, sql: str, **params) -> None:
    """Escritura directa en la base: deja una fila como la dejó la historia (o la revierte)."""
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor)() as s:
            await s.execute(text(sql), params)
            await s.commit()
    finally:
        await motor.dispose()


async def _filas(esc, sql: str, **params):
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor)() as s:
            return (await s.execute(text(sql), params)).all()
    finally:
        await motor.dispose()


async def _eventos_del_lote(esc) -> int:
    return int(await _en_base(
        esc, "SELECT count(*) FROM operational_events WHERE lot_id = :l", l=esc["lote"]))


async def _columna_destino(esc, evento_id: int):
    """`operational_events.destination_hatchery_id` tal como quedó en la base."""
    return await _en_base(
        esc, "SELECT destination_hatchery_id FROM operational_events WHERE id = :e",
        e=evento_id)


async def _rechazo(r, regla: str, mensaje: str) -> None:
    """El rechazo funcional: 400 con su regla y su mensaje, en español."""
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == regla, r.text
    assert r.json().get("detail") == mensaje, r.text


# ── DEC-11 · la planta destino declarada ha de ser válida y coherente ─────────


async def test_dec11_01_planta_propia_activa_con_transporte_se_guarda_y_se_lee(
        http_client, esc1110e):
    """`DEC-11`: el despacho a una planta propia y activa con transporte se persiste con su planta.

    La columna guarda la planta **declarada** y la lectura la devuelve con su nombre.
    """
    r = await _despachar(http_client, esc1110e,
                         destination_hatchery_id=esc1110e["hat_a1"],
                         transport_id=esc1110e["tr_a"])
    assert r.status_code == 201, r.text

    evento_id = r.json()["id"]
    assert await _columna_destino(esc1110e, evento_id) == esc1110e["hat_a1"]

    lectura = await http_client.get(f"{OPS}/{evento_id}",
                                    headers=_token(esc1110e["u_a"]))
    assert lectura.status_code == 200, lectura.text
    assert lectura.json()["planta_destino"] == esc1110e["hat_a1"], lectura.text
    assert lectura.json()["planta_destino_nombre"] == esc1110e["hat_a1_nombre"], lectura.text


async def test_dec11_02_planta_de_otra_empresa_es_br07_y_no_persiste_nada(
        http_client, esc1110e):
    """`BR-07`: la planta destino ha de ser de la empresa del evento; la de B se rechaza."""
    antes = await _eventos_del_lote(esc1110e)
    r = await _despachar(http_client, esc1110e,
                         destination_hatchery_id=esc1110e["hat_b"],
                         transport_id=esc1110e["tr_a"])
    await _rechazo(r, "BR-07", "Planta no encontrado")
    assert await _eventos_del_lote(esc1110e) == antes, "no debe persistirse nada"


async def test_dec11_03_planta_inactiva_es_br07_y_no_persiste_nada(http_client, esc1110e):
    """`BR-07`: una planta de la empresa pero inactiva tampoco es destino válido."""
    antes = await _eventos_del_lote(esc1110e)
    r = await _despachar(http_client, esc1110e,
                         destination_hatchery_id=esc1110e["hat_a_off"],
                         transport_id=esc1110e["tr_a"])
    await _rechazo(r, "BR-07", "Planta inactiva")
    assert await _eventos_del_lote(esc1110e) == antes, "no debe persistirse nada"


async def test_dec11_04_formato_transitorio_deriva_la_planta_de_la_incubadora(
        http_client, esc1110e):
    """El formato transitorio —solo la máquina— se acepta y **deriva** la planta de la máquina."""
    r = await _despachar(http_client, esc1110e,
                         hatchery_params=[{"incubator_id": esc1110e["inc_a1"]}],
                         transport_id=esc1110e["tr_a"])
    assert r.status_code == 201, r.text
    assert await _columna_destino(esc1110e, r.json()["id"]) == esc1110e["hat_a1"]


async def test_dec11_05_incubadora_de_otra_planta_que_la_declarada_es_br07(
        http_client, esc1110e):
    """`BR-07`: si se declara planta y máquina, la máquina ha de ser de esa planta."""
    antes = await _eventos_del_lote(esc1110e)
    r = await _despachar(http_client, esc1110e,
                         destination_hatchery_id=esc1110e["hat_a2"],
                         hatchery_params=[{"incubator_id": esc1110e["inc_a1"]}],
                         transport_id=esc1110e["tr_a"])
    await _rechazo(r, "BR-07", "La incubadora no pertenece a la planta seleccionada")
    assert await _eventos_del_lote(esc1110e) == antes, "no debe persistirse nada"


# ── DEC-10 · el destino es obligatorio y la planta incubadora exige transporte ─


async def test_dec10_01_sin_ningun_destino_es_rr40_y_no_persiste_nada(http_client, esc1110e):
    """`RR-40`: sin planta, sin máquina y sin granja destino no hay despacho."""
    antes = await _eventos_del_lote(esc1110e)
    r = await _despachar(http_client, esc1110e)
    await _rechazo(r, "RR-40", "Indique el destino del despacho de huevos")
    assert await _eventos_del_lote(esc1110e) == antes, "no debe persistirse nada"


async def test_dec10_02_solo_granja_destino_sin_transporte_se_acepta(http_client, esc1110e):
    """`RR-41` es de la planta incubadora: a una granja se despacha sin transporte.

    Se cuenta **antes y después** —un evento más— y no un total fijo: el archivo entero comparte
    el lote y el número absoluto de eventos depende del orden en que corran los casos.
    """
    antes = await _eventos_del_lote(esc1110e)
    r = await _despachar(http_client, esc1110e,
                         destination_farm_id=esc1110e["farm_dest"])
    assert r.status_code == 201, r.text
    assert await _eventos_del_lote(esc1110e) == antes + 1, "el despacho, y nada más"


async def test_dec10_03_planta_sin_transporte_es_rr41_y_no_persiste_nada(
        http_client, esc1110e):
    """`RR-41`: despachar a una planta incubadora exige transporte."""
    antes = await _eventos_del_lote(esc1110e)
    r = await _despachar(http_client, esc1110e,
                         destination_hatchery_id=esc1110e["hat_a1"])
    await _rechazo(r, "RR-41",
                   "El transporte es obligatorio cuando los huevos se despachan a una planta incubadora")
    assert await _eventos_del_lote(esc1110e) == antes, "no debe persistirse nada"


async def test_dec10_04_incubadora_sin_transporte_es_rr41_y_no_persiste_nada(
        http_client, esc1110e):
    """`RR-41` mira la planta **efectiva**: la máquina sola ya es despacho a planta incubadora."""
    antes = await _eventos_del_lote(esc1110e)
    r = await _despachar(http_client, esc1110e,
                         hatchery_params=[{"incubator_id": esc1110e["inc_a1"]}])
    await _rechazo(r, "RR-41",
                   "El transporte es obligatorio cuando los huevos se despachan a una planta incubadora")
    assert await _eventos_del_lote(esc1110e) == antes, "no debe persistirse nada"


# ── DEC-11 · el histórico no se transforma; la migración no rellena ────────────


async def test_dec11_06_despacho_historico_con_maquina_deduce_la_planta_sin_reescribirlo(
        http_client, esc1110e):
    """`DEC-11`: el despacho anterior a la migración —solo la máquina— se lee deduciendo su planta.

    Se reproduce dejando la columna en `NULL` por SQL, que es como la dejó la migración en todo
    el histórico: la lectura devuelve la planta de la incubadora y **no** reescribe la fila.
    """
    r = await _despachar(http_client, esc1110e,
                         hatchery_params=[{"incubator_id": esc1110e["inc_a1"]}],
                         transport_id=esc1110e["tr_a"])
    assert r.status_code == 201, r.text
    evento_id = r.json()["id"]
    assert await _columna_destino(esc1110e, evento_id) == esc1110e["hat_a1"]

    await _ejecutar(
        esc1110e,
        "UPDATE operational_events SET destination_hatchery_id = NULL WHERE id = :e", e=evento_id)

    lectura = await http_client.get(f"{OPS}/{evento_id}", headers=_token(esc1110e["u_a"]))
    assert lectura.status_code == 200, lectura.text
    assert lectura.json()["planta_destino"] == esc1110e["hat_a1"], lectura.text
    assert lectura.json()["planta_destino_nombre"] == esc1110e["hat_a1_nombre"], lectura.text
    assert await _columna_destino(esc1110e, evento_id) is None, (
        "la lectura no transforma el histórico: la columna sigue nula")


async def test_dec11_07_solo_granja_destino_no_inventa_planta(http_client, esc1110e):
    """`DEC-11`: sin planta ni máquina no hay planta destino que deducir; no se inventa ninguna."""
    r = await _despachar(http_client, esc1110e,
                         destination_farm_id=esc1110e["farm_dest"])
    assert r.status_code == 201, r.text

    lectura = await http_client.get(f"{OPS}/{r.json()['id']}",
                                    headers=_token(esc1110e["u_a"]))
    assert lectura.status_code == 200, lectura.text
    assert lectura.json()["planta_destino"] is None, lectura.text
    assert lectura.json()["planta_destino_nombre"] is None, lectura.text


#: La migración de `DEC-11` · `DEC-10`, leída como texto: no se importa ni se ejecuta aquí.
RUTA_MIGRACION_DEC11 = (
    pathlib.Path(__file__).resolve().parents[1] / "alembic" / "versions"
    / "k6f7a8b9c0d1_dec11_dec10_event_destination_hatchery.py")


async def test_dec11_08_la_migracion_anade_columna_indice_y_clave_sin_rellenar():
    """`DEC-11`: la migración solo añade la columna (con su clave y su índice), **sin relleno**.

    Y su marcha atrás se detiene (`RuntimeError`) si la columna tiene algún valor: borrarla
    perdería en silencio el destino que los despachos nuevos sí declararon.
    """
    assert RUTA_MIGRACION_DEC11.exists(), f"falta la migración: {RUTA_MIGRACION_DEC11}"
    texto = RUTA_MIGRACION_DEC11.read_text(encoding="utf-8")

    assert 'down_revision = "j5e6f7a8b9c0"' in texto, "la migración ha de colgar de la anterior"
    assert "fk_operational_events_destination_hatchery_id" in texto
    assert "ix_operational_events_destination_hatchery_id" in texto
    assert "RuntimeError" in texto, "el downgrade ha de detenerse si hay destinos declarados"
    assert "UPDATE operational_events" not in texto, "la migración no rellena el histórico"
    assert "INSERT INTO operational_events" not in texto, "ni inventa filas"


# ── DEC-10 · el orden de las reglas del alta ───────────────────────────────────


async def test_dec10_05a_tipo_de_huevo_no_fertil_se_rechaza_antes_que_el_destino(
        http_client, esc1110e):
    """El tipo de huevo va primero: sin destino, un despacho de huevo sucio no responde `RR-40`.

    `GA-REM-005-F` (`R-172`): a la incubadora solo va huevo fértil, y ese rechazo (`BR-02`) es
    anterior a `RR-40`.
    """
    antes = await _eventos_del_lote(esc1110e)
    r = await _despachar(http_client, esc1110e,
                         egg_movements=[{"egg_type": "dirty", "quantity": CANTIDAD}])
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "BR-02", r.text
    detalle = r.json().get("detail") or ""
    assert detalle.startswith("El despacho a incubadora es de huevo fértil"), r.text
    assert "dirty" in detalle, r.text
    assert await _eventos_del_lote(esc1110e) == antes, "no debe persistirse nada"


async def test_dec10_05b_sin_destino_y_cantidad_excesiva_es_rr40_y_no_br02(
        http_client, esc1110e):
    """`RR-40` va antes que el saldo: sin destino, la cantidad excesiva no responde `BR-02`."""
    antes = await _eventos_del_lote(esc1110e)
    r = await _despachar(http_client, esc1110e,
                         egg_movements=[{"egg_type": "fertile", "quantity": SALDO * 5}])
    await _rechazo(r, "RR-40", "Indique el destino del despacho de huevos")
    assert await _eventos_del_lote(esc1110e) == antes, "no debe persistirse nada"


async def test_dec10_05c_planta_sin_transporte_y_cantidad_excesiva_es_rr41_y_no_br02(
        http_client, esc1110e):
    """`RR-41` va antes que el saldo: a una planta sin transporte no se le responde `BR-02`."""
    antes = await _eventos_del_lote(esc1110e)
    r = await _despachar(http_client, esc1110e,
                         destination_hatchery_id=esc1110e["hat_a1"],
                         egg_movements=[{"egg_type": "fertile", "quantity": SALDO * 5}])
    await _rechazo(r, "RR-41",
                   "El transporte es obligatorio cuando los huevos se despachan a una planta incubadora")
    assert await _eventos_del_lote(esc1110e) == antes, "no debe persistirse nada"


# ── DEC-10 · la edición no reevalúa el destino; el emparejamiento sigue intacto ─


async def test_dec10_06_el_put_no_reevalua_el_destino_y_deniega_la_planta_ajena(
        http_client, esc1110e):
    """`DEC-10`: `RR-40` y `RR-41` no son retroactivas; `BR-07` sí se comprueba al editar.

    Un despacho histórico —guardado sin destino ni transporte— sigue editándose en sus demás
    campos; cambiar la planta destino a una de otra empresa se deniega y no deja rastro.
    """
    r = await _despachar(http_client, esc1110e,
                         destination_hatchery_id=esc1110e["hat_a1"],
                         transport_id=esc1110e["tr_a"])
    assert r.status_code == 201, r.text
    evento_id = r.json()["id"]
    await _ejecutar(
        esc1110e,
        "UPDATE operational_events SET destination_hatchery_id = NULL,"
        " destination_farm_id = NULL, transport_id = NULL WHERE id = :e", e=evento_id)

    edicion = await http_client.put(f"{OPS}/{evento_id}", headers=_token(esc1110e["u_a"]),
                                    json={"observations": "DEC1110E edición de un histórico"})
    assert edicion.status_code == 200, edicion.text
    assert edicion.json()["observations"] == "DEC1110E edición de un histórico", edicion.text

    ajena = await http_client.put(f"{OPS}/{evento_id}", headers=_token(esc1110e["u_a"]),
                                  json={"destination_hatchery_id": esc1110e["hat_b"]})
    await _rechazo(ajena, "BR-07", "Planta no encontrado")
    assert await _columna_destino(esc1110e, evento_id) is None, "la fila no cambia"


async def _lote_en_granja_destino(esc):
    """Galpón y lote de planta incubadora de la empresa A en la granja destino `farm_dest`."""
    from app.masters.models import BirdTypeEnum, House, Lot, LotStatus

    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor, expire_on_commit=False)() as s:
            galpon = House(farm_id=esc["farm_dest"], name=f"{PREFIJO}HDES")
            s.add(galpon)
            await s.flush()
            lote = Lot(company_id=esc["a"], lot_code=f"{PREFIJO}LD-{uuid.uuid4().hex[:8]}",
                       bird_type=BirdTypeEnum.HATCHERY, status=LotStatus.ACTIVE,
                       activation_type="normal", farm_id=esc["farm_dest"],
                       house_id=galpon.id, start_date=lot_start_date())
            s.add(lote)
            await s.flush()
            await s.commit()
            return {"lote": lote.id, "galpon": galpon.id}
    finally:
        await motor.dispose()


async def test_dec10_07_el_emparejamiento_por_granja_destino_sigue_intacto(
        http_client, esc1110e):
    """`DEC-11` no toca el emparejamiento por `destination_farm_id` (`spec.md §4.9`).

    El despacho declara **a la vez** la planta y la granja destino; la recepción en un lote de la
    granja destino sigue creando el vínculo generacional. El despacho del caso se fecha un día
    atrás —los demás casos usan `recent_event_date()`, siete días— para que sea el que el
    emparejamiento encuentra por ser el más reciente hacia esa granja, sin depender del orden.
    """
    destino = await _lote_en_granja_destino(esc1110e)
    despacho = await _despachar(http_client, esc1110e,
                                destination_farm_id=esc1110e["farm_dest"],
                                destination_hatchery_id=esc1110e["hat_a1"],
                                transport_id=esc1110e["tr_a"],
                                event_date=iso_days_ago(1))
    assert despacho.status_code == 201, despacho.text
    despacho_id = despacho.json()["id"]

    recepcion = await http_client.post(OPS, headers=_token(esc1110e["u_a"]), json={
        "lot_id": destino["lote"], "farm_id": esc1110e["farm_dest"],
        "house_id": destino["galpon"], "event_type": "egg_reception_hatchery",
        "event_date": recent_event_date(),
        "egg_movements": [{"egg_type": "fertile", "quantity": CANTIDAD}],
    })
    assert recepcion.status_code == 201, recepcion.text

    vinculos = await _filas(
        esc1110e,
        "SELECT dispatch_event_id, source_lot_id, hatchery_lot_id FROM egg_batches"
        " WHERE hatchery_lot_id = :l", l=destino["lote"])
    assert len(vinculos) == 1, f"debe quedar un único vínculo: {vinculos}"
    assert vinculos[0][0] == despacho_id, vinculos
    assert vinculos[0][1] == esc1110e["lote"], vinculos


async def test_dec10_08_otros_tipos_de_evento_no_responden_rr40_ni_rr41(
        http_client, esc1110e):
    """`RR-40` y `RR-41` son del **despacho de huevos**: la recolección no las responde."""
    assert esc1110e["saldo_regla"] not in ("RR-40", "RR-41"), (
        f"la recolección del saldo inicial respondió {esc1110e['saldo_regla']!r}")

    r = await http_client.post(OPS, headers=_token(esc1110e["u_a"]), json={
        "lot_id": esc1110e["lote"], "farm_id": esc1110e["farm_origen"],
        "house_id": esc1110e["house_origen"], "event_type": "egg_collection",
        "event_date": recent_event_date(),
        "egg_movements": [{"egg_type": "fertile", "quantity": CANTIDAD}],
    })
    assert r.status_code == 201, r.text
    assert r.json().get("rule") not in ("RR-40", "RR-41"), r.text
