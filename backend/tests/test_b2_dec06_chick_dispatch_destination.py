"""`DEC-06` (fase 1) · `RR-42` — el despacho de pollitos declara su granja destino.

La propietaria ratificó (`DEC-06`, fase 1) que el **despacho de pollitos** ha de decir a dónde
va: una **granja propia** de la empresa. Lo que se gobierna al operar:

- `RR-42`: sin `destination_farm_id` el despacho de pollitos no existe — mensaje exacto
  «Indique la granja destino del despacho de pollitos», `400` como `RR-40` / `RR-41`.
- `BR-07`: la granja destino ha de ser de la **empresa efectiva**. No se duplica la regla: la
  verifica `verificar_ubicacion` (`tenancy.py`) como para cualquier otra ubicación del evento,
  y aquí solo se comprueba que sigue rechazando la granja ajena y la inexistente.
- El orden importa: `RR-42` va **antes** que el saldo (`BR-04`), de modo que un despacho sin
  destino y con cantidad excesiva responde `RR-42`; con destino, el saldo sigue vigente.
- **No es retroactiva**: un despacho histórico guardado sin granja destino se sigue editando
  en sus demás campos (`PUT`), pero la edición no es la puerta de atrás de la regla — retirar
  la granja que el despacho ya declaraba se rechaza con `RR-42`.
- Los demás despachos —`egg_dispatch`— no responden `RR-42`.

El despacho con granja destino propia que tiene recepción de aves en esa granja sigue creando
el vínculo `ChickBatch`: `RR-42` no toca la trazabilidad.

```
A: farm_ori (house_ori) · lote de incubadora con pollitos viables · farm_ave (house_ave)
   · lote de reproductora con huevos fértiles · planta_a · tr_a · granja destino nueva por caso
B: farm_b
```

PREFIJO `DEC06P-`.
"""
from __future__ import annotations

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
from tests.time_reference import lot_start_date, recent_event_date

pytestmark = pytest.mark.asyncio

PREFIJO = "DEC06P-"
UNIDADES = ("breeder", "hatchery", "broiler")
#: Pollitos que despacha cada caso con éxito.
CANTIDAD = 10
#: Pollitos viables que se siembran en el lote de incubadora: holgado para todo el caso.
SALDO = 500
#: Huevos fértiles del lote de reproductora (`dec06_10`, la regresión del `egg_dispatch`).
HUEVOS = 500
#: Una granja que no existe en ninguna empresa.
FARM_INEXISTENTE = 987_654_321
OPS = "/api/v1/operations"


def _token(user_id: int) -> dict:
    return {"Authorization": f"Bearer {create_access_token(data={'sub': str(user_id)})}"}


sys.path.insert(0, str(Path(__file__).parent))


@pytest_asyncio.fixture
async def esc06(http_client, test_database_url):
    """Empresa A con su lote de incubadora (pollitos viables) y su lote de reproductora (huevos
    fértiles); B con una granja propia. Cada caso crea **su** granja destino.
    """
    from app.auth.models import Permission, PermissionAction, Role, User
    from app.auth.security import hash_password
    from app.business_units.models import BusinessUnit, CompanyBusinessUnit
    from app.business_units.service import conceder_unidad
    from app.masters.models import (
        BirdTypeEnum, Company, Farm, FarmType, Hatchery, House, Lot, LotStatus, Transport,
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
            for modulo, accion in (("operations", PermissionAction.CREATE),
                                   ("operations", PermissionAction.UPDATE),
                                   ("operations", PermissionAction.READ),
                                   ("lots", PermissionAction.READ)):
                s.add(Permission(role_id=rol.id, module=modulo, action=accion,
                                 scope_type="company"))
            usuario = User(first_name="DEC06", last_name="Pollitos",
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

        farm_ori = Farm(company_id=a.id, name=f"{PREFIJO}FORI-{uuid.uuid4().hex[:5]}",
                        farm_type=FarmType.BREEDING, is_active=True)
        farm_ave = Farm(company_id=a.id, name=f"{PREFIJO}FHU-{uuid.uuid4().hex[:5]}",
                        farm_type=FarmType.BREEDING, is_active=True)
        farm_b = Farm(company_id=b.id, name=f"{PREFIJO}FB-{uuid.uuid4().hex[:5]}",
                      farm_type=FarmType.FATTENING, is_active=True)
        s.add_all([farm_ori, farm_ave, farm_b])
        await s.flush()
        house_ori = House(farm_id=farm_ori.id, name=f"{PREFIJO}HO-{uuid.uuid4().hex[:5]}",
                          capacity=100_000, is_active=True)
        house_ave = House(farm_id=farm_ave.id, name=f"{PREFIJO}HH-{uuid.uuid4().hex[:5]}",
                          capacity=100_000, is_active=True)
        planta_a = Hatchery(company_id=a.id, name=f"{PREFIJO}P-{uuid.uuid4().hex[:5]}",
                            code=f"{PREFIJO}C-{uuid.uuid4().hex[:4]}", is_active=True)
        tr_a = Transport(company_id=a.id, name=f"{PREFIJO}TA",
                         plate=f"{PREFIJO}TA-{uuid.uuid4().hex[:4]}", is_active=True)
        s.add_all([house_ori, house_ave, planta_a, tr_a])
        await s.flush()

        lote_pollitos = Lot(company_id=a.id, lot_code=f"{PREFIJO}LP-{uuid.uuid4().hex[:8]}",
                            bird_type=BirdTypeEnum.HATCHERY, status=LotStatus.ACTIVE,
                            activation_type="normal", farm_id=farm_ori.id,
                            house_id=house_ori.id, start_date=lot_start_date())
        lote_huevos = Lot(company_id=a.id, lot_code=f"{PREFIJO}LH-{uuid.uuid4().hex[:8]}",
                          bird_type=BirdTypeEnum.BREEDER, status=LotStatus.ACTIVE,
                          activation_type="normal", farm_id=farm_ave.id,
                          house_id=house_ave.id, start_date=lot_start_date())
        s.add_all([lote_pollitos, lote_huevos])
        await s.flush()
        await s.commit()

        datos = {"url": test_database_url, "a": a.id, "b": b.id,
                 "u_a": usuarios[0].id, "u_b": usuarios[1].id,
                 "farm_ori": farm_ori.id, "house_ori": house_ori.id,
                 "farm_ave": farm_ave.id, "house_ave": house_ave.id,
                 "farm_b": farm_b.id, "planta_a": planta_a.id, "tr_a": tr_a.id,
                 "lote_pollitos": lote_pollitos.id, "lote_huevos": lote_huevos.id}

    # Pollitos viables del lote de incubadora (`BR-04`): un nacimiento previo por el alta real.
    nacimiento = await http_client.post(OPS, headers=_token(datos["u_a"]), json={
        "lot_id": datos["lote_pollitos"], "farm_id": datos["farm_ori"],
        "house_id": datos["house_ori"], "event_type": "birth_registration",
        "event_date": recent_event_date(),
        "bird_movements": [{"sex": "mixed", "quantity": SALDO}],
        "chicks_healthy": SALDO, "chicks_weak": 0,
    })
    assert nacimiento.status_code == 201, nacimiento.text
    #: `RR-42` es del **despacho de pollitos**: el nacimiento del escenario no la responde.
    datos["nacimiento_regla"] = nacimiento.json().get("rule")

    # Huevos fértiles del lote de reproductora: el `egg_dispatch` de la regresión negativa.
    recoleccion = await http_client.post(OPS, headers=_token(datos["u_a"]), json={
        "lot_id": datos["lote_huevos"], "farm_id": datos["farm_ave"],
        "house_id": datos["house_ave"], "event_type": "egg_collection",
        "event_date": recent_event_date(),
        "egg_movements": [{"egg_type": "fertile", "quantity": HUEVOS}],
    })
    assert recoleccion.status_code == 201, recoleccion.text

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
            "DELETE FROM egg_batches WHERE source_lot_id IN"
            " (SELECT id FROM lots WHERE lot_code LIKE :p)"
            " OR hatchery_lot_id IN (SELECT id FROM lots WHERE lot_code LIKE :p)",
            "DELETE FROM operational_events WHERE lot_id IN"
            " (SELECT id FROM lots WHERE lot_code LIKE :p)",
            "DELETE FROM lots WHERE lot_code LIKE :p",
            "DELETE FROM transports WHERE company_id IN"
            " (SELECT id FROM companies WHERE name LIKE :p)",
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


async def _en_base(esc, sql: str, **params):
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor)() as s:
            return (await s.execute(text(sql), params)).scalar()
    finally:
        await motor.dispose()


async def _filas(esc, sql: str, **params):
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor)() as s:
            return (await s.execute(text(sql), params)).all()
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


async def _granja_propia(esc, company_key: str = "a") -> int:
    """Una granja **propia y nueva por despacho**: ningún caso comparte granja destino."""
    from app.masters.models import Farm, FarmType

    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor, expire_on_commit=False)() as s:
            granja = Farm(company_id=esc[company_key],
                          name=f"{PREFIJO}FD-{uuid.uuid4().hex[:6]}",
                          farm_type=FarmType.FATTENING, is_active=True)
            s.add(granja)
            await s.flush()
            await s.commit()
            return granja.id
    finally:
        await motor.dispose()


async def _galpon_y_lote_de_engorde(esc, granja: int) -> dict:
    """Galpón y lote de engorde de la empresa A en la granja destino indicada."""
    from app.masters.models import BirdTypeEnum, House, Lot, LotStatus

    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor, expire_on_commit=False)() as s:
            galpon = House(farm_id=granja, name=f"{PREFIJO}HG-{uuid.uuid4().hex[:5]}",
                           capacity=100_000, is_active=True)
            s.add(galpon)
            await s.flush()
            lote = Lot(company_id=esc["a"], lot_code=f"{PREFIJO}LE-{uuid.uuid4().hex[:8]}",
                       bird_type=BirdTypeEnum.BROILER, status=LotStatus.ACTIVE,
                       activation_type="normal", farm_id=granja, house_id=galpon.id,
                       start_date=lot_start_date())
            s.add(lote)
            await s.flush()
            await s.commit()
            return {"galpon": galpon.id, "lote": lote.id}
    finally:
        await motor.dispose()


async def _despachar_pollitos(http_client, esc, **extra):
    """Alta de un `chick_dispatch` desde el lote de incubadora, con el destino que pida el caso.

    Granja y galpón del lote viajan siempre en el cuerpo: sin ellos y con un lote sin planta el
    rechazo sería `BR-08` antes que `RR-42`, y lo que se mide aquí es la granja destino.
    """
    cuerpo = {"lot_id": esc["lote_pollitos"], "farm_id": esc["farm_ori"],
              "house_id": esc["house_ori"], "event_type": "chick_dispatch",
              "event_date": recent_event_date(),
              "bird_movements": [{"sex": "mixed", "quantity": CANTIDAD}]}
    cuerpo.update(extra)
    return await http_client.post(OPS, headers=_token(esc["u_a"]), json=cuerpo)


async def _eventos_del_lote(esc) -> int:
    return int(await _en_base(
        esc, "SELECT count(*) FROM operational_events WHERE lot_id = :l",
        l=esc["lote_pollitos"]))


async def _columna_destino(esc, evento_id: int):
    """`operational_events.destination_farm_id` tal como quedó en la base."""
    return await _en_base(
        esc, "SELECT destination_farm_id FROM operational_events WHERE id = :e", e=evento_id)


def _rechazo(r, regla: str, mensaje: str) -> None:
    """El rechazo funcional: 400 con su regla y su mensaje, en español."""
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == regla, r.text
    assert r.json().get("detail") == mensaje, r.text


# ── RR-42 · el alta del despacho de pollitos declara su granja destino ─────────


async def test_dec06_01_granja_destino_propia_se_guarda_y_se_lee(http_client, esc06):
    """`RR-42`: el despacho de pollitos con granja destino propia se persiste con su granja."""
    granja = await _granja_propia(esc06)
    r = await _despachar_pollitos(http_client, esc06, destination_farm_id=granja)
    assert r.status_code == 201, r.text

    evento_id = r.json()["id"]
    assert await _columna_destino(esc06, evento_id) == granja

    lectura = await http_client.get(f"{OPS}/{evento_id}", headers=_token(esc06["u_a"]))
    assert lectura.status_code == 200, lectura.text
    assert lectura.json()["destination_farm_id"] == granja, lectura.text


async def test_dec06_02_sin_granja_destino_es_rr42_y_no_persiste_nada(http_client, esc06):
    """`RR-42`: sin granja destino el despacho de pollitos no existe."""
    antes = await _eventos_del_lote(esc06)
    r = await _despachar_pollitos(http_client, esc06)
    _rechazo(r, "RR-42", "Indique la granja destino del despacho de pollitos")
    assert await _eventos_del_lote(esc06) == antes, "no debe persistirse nada"


async def test_dec06_03_granja_destino_de_otra_empresa_es_br07_y_no_persiste_nada(
        http_client, esc06):
    """`BR-07`: la granja destino ha de ser de la empresa del evento; la de B se rechaza."""
    antes = await _eventos_del_lote(esc06)
    r = await _despachar_pollitos(http_client, esc06, destination_farm_id=esc06["farm_b"])
    _rechazo(r, "BR-07", "Granja destino no encontrado")
    assert await _eventos_del_lote(esc06) == antes, "no debe persistirse nada"


async def test_dec06_04_granja_destino_inexistente_es_br07_y_no_persiste_nada(http_client, esc06):
    """`BR-07`: una granja que no existe tampoco es destino del despacho."""
    antes = await _eventos_del_lote(esc06)
    r = await _despachar_pollitos(http_client, esc06, destination_farm_id=FARM_INEXISTENTE)
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "BR-07", r.text
    assert await _eventos_del_lote(esc06) == antes, "no debe persistirse nada"


async def test_dec06_05_sin_destino_y_cantidad_excesiva_es_rr42_y_no_br04(
        http_client, esc06):
    """`RR-42` va antes que el saldo: sin destino, la cantidad excesiva no responde `BR-04`."""
    antes = await _eventos_del_lote(esc06)
    r = await _despachar_pollitos(
        http_client, esc06,
        bird_movements=[{"sex": "mixed", "quantity": SALDO * 5}])
    _rechazo(r, "RR-42", "Indique la granja destino del despacho de pollitos")
    assert await _eventos_del_lote(esc06) == antes, "no debe persistirse nada"


async def test_dec06_06_con_destino_y_cantidad_excesiva_es_br04(http_client, esc06):
    """El saldo sigue vigente: con granja destino, los pollitos que no existen son `BR-04`."""
    granja = await _granja_propia(esc06)
    antes = await _eventos_del_lote(esc06)
    r = await _despachar_pollitos(
        http_client, esc06, destination_farm_id=granja,
        bird_movements=[{"sex": "mixed", "quantity": SALDO * 5}])
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "BR-04", r.text
    assert await _eventos_del_lote(esc06) == antes, "no debe persistirse nada"


# ── RR-42 · la edición: no retroactiva, pero no borra el destino declarado ─────


async def test_dec06_07_el_put_de_un_historico_sin_destino_sigue_siendo_posible(
        http_client, esc06):
    """`RR-42` no es retroactiva: un despacho histórico sin granja se edita en sus demás campos.

    Se reproduce dejando la columna en `NULL` por SQL, que es como la dejó la historia en todo
    el registro anterior a la regla.
    """
    granja = await _granja_propia(esc06)
    despacho = await _despachar_pollitos(http_client, esc06, destination_farm_id=granja)
    assert despacho.status_code == 201, despacho.text
    evento_id = despacho.json()["id"]
    await _ejecutar(
        esc06, "UPDATE operational_events SET destination_farm_id = NULL WHERE id = :e",
        e=evento_id)

    edicion = await http_client.put(
        f"{OPS}/{evento_id}", headers=_token(esc06["u_a"]),
        json={"observations": "DEC06P edición de un histórico"})
    assert edicion.status_code == 200, edicion.text
    assert edicion.json()["observations"] == "DEC06P edición de un histórico", edicion.text
    assert edicion.json()["destination_farm_id"] is None, edicion.text


async def test_dec06_07b_el_put_con_destino_nulo_explicito_sobre_un_historico_sin_destino_es_posible(
        http_client, esc06):
    """`RR-42` no es retroactiva ni aunque el cliente reenvíe la granja vacía.

    Sobre un despacho **histórico** que nunca tuvo granja destino, un `PUT` que manda
    `destination_farm_id: null` explícito se acepta y la fila sigue sin destino: la regla solo
    mira la granja que el despacho ya declaraba, no la que el cuerpo reenvía.
    """
    granja = await _granja_propia(esc06)
    despacho = await _despachar_pollitos(http_client, esc06, destination_farm_id=granja)
    assert despacho.status_code == 201, despacho.text
    evento_id = despacho.json()["id"]
    await _ejecutar(
        esc06, "UPDATE operational_events SET destination_farm_id = NULL WHERE id = :e",
        e=evento_id)

    edicion = await http_client.put(
        f"{OPS}/{evento_id}", headers=_token(esc06["u_a"]),
        json={"observations": "DEC06P edición con destino nulo explícito",
              "destination_farm_id": None})
    assert edicion.status_code == 200, edicion.text
    assert edicion.json()["observations"] == "DEC06P edición con destino nulo explícito", (
        edicion.text)
    assert edicion.json()["destination_farm_id"] is None, edicion.text
    assert await _columna_destino(esc06, evento_id) is None, "la fila sigue sin destino"


async def test_dec06_08_el_put_que_borra_la_granja_destino_es_rr42(http_client, esc06):
    """La edición no es la puerta de atrás: retirar la granja declarada se rechaza con `RR-42`."""
    granja = await _granja_propia(esc06)
    despacho = await _despachar_pollitos(http_client, esc06, destination_farm_id=granja)
    assert despacho.status_code == 201, despacho.text
    evento_id = despacho.json()["id"]

    borrado = await http_client.put(
        f"{OPS}/{evento_id}", headers=_token(esc06["u_a"]),
        json={"destination_farm_id": None})
    _rechazo(borrado, "RR-42", "Indique la granja destino del despacho de pollitos")
    assert await _columna_destino(esc06, evento_id) == granja, "la fila no cambia"


# ── RR-42 · la trazabilidad de pollitos sigue intacta ──────────────────────────


async def test_dec06_09_despacho_con_destino_y_recepcion_crea_el_vinculo_de_pollitos(
        http_client, esc06):
    """`RR-42` no toca la trazabilidad: con recepción de aves en la granja destino hay `ChickBatch`.

    La recepción se registra **antes** del despacho: el emparejamiento por granja destino
    (`spec.md §4.9`) busca la recepción viva en un lote de esa granja cuando el despacho nace.
    """
    granja = await _granja_propia(esc06)
    destino = await _galpon_y_lote_de_engorde(esc06, granja)

    # La recepción de un lote de **engorde** no declara el cuadre de reproductoras (`BR-20`):
    # los pollitos llegan y ya.
    recepcion = await http_client.post(OPS, headers=_token(esc06["u_a"]), json={
        "lot_id": destino["lote"], "farm_id": granja, "house_id": destino["galpon"],
        "event_type": "bird_reception", "event_date": recent_event_date(),
        "bird_movements": [{"sex": "mixed", "quantity": CANTIDAD}],
    })
    assert recepcion.status_code == 201, recepcion.text

    despacho = await _despachar_pollitos(http_client, esc06, destination_farm_id=granja)
    assert despacho.status_code == 201, despacho.text

    vinculos = await _filas(
        esc06,
        "SELECT dispatch_event_id, hatchery_lot_id, destination_lot_id, quantity_dispatched"
        " FROM chick_batches WHERE hatchery_lot_id = :l", l=esc06["lote_pollitos"])
    assert len(vinculos) == 1, f"debe quedar un único vínculo: {vinculos}"
    assert vinculos[0][0] == despacho.json()["id"], vinculos
    assert vinculos[0][2] == destino["lote"], vinculos
    assert vinculos[0][3] == CANTIDAD, vinculos


# ── RR-42 · los demás despachos no la responden ────────────────────────────────


async def test_dec06_10_el_despacho_de_huevos_no_exige_granja_destino(http_client, esc06):
    """`RR-42` es del **despacho de pollitos**: el de huevos sigue respondiendo `RR-40`/`RR-41`."""
    assert esc06["nacimiento_regla"] != "RR-42", (
        f"el nacimiento del escenario respondió {esc06['nacimiento_regla']!r}")

    r = await http_client.post(OPS, headers=_token(esc06["u_a"]), json={
        "lot_id": esc06["lote_huevos"], "farm_id": esc06["farm_ave"],
        "house_id": esc06["house_ave"], "event_type": "egg_dispatch",
        "event_date": recent_event_date(),
        "egg_movements": [{"egg_type": "fertile", "quantity": CANTIDAD}],
        "destination_hatchery_id": esc06["planta_a"], "transport_id": esc06["tr_a"],
    })
    assert r.status_code == 201, r.text
    assert r.json().get("rule") != "RR-42", r.text
    assert r.json()["destination_farm_id"] is None, r.text
