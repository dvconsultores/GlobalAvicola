"""`GA-UAT-BREEDER-PRODUCTION-S1` / `HATCHERY-S2` · hallazgo `RP-S1-05B` (ROJO → VERDE).

La usuaria de QA guardó una salida de aves (`bird_exit`) con peso promedio `-999` en
machos y en hembras: el alta lo aceptó con `201` porque `BirdMovementSchema.avg_weight`
(igual que `EggMovementSchema.avg_weight`) no declaraba restricción alguna. El contrato
de su informe es que el peso promedio —en gramos— **solo acepta valores finitos `>= 0`**.

Detalles del contrato que estas pruebas fijan:

* ausente (`None`) sigue siendo válido: peso desconocido no es cero;
* `0` **se acepta** (`>= 0`, no `> 0`);
* negativos, `NaN`, `Infinity` y `-Infinity` se rechazan con el mismo 4xx que ya recibe
  una `quantity` negativa;
* el valor se persiste sin redondeo ni transformación.

La plantilla de datos (lote, granja/galpón, usuario, permisos y fechas) es la de
`test_r190_br08_contract.py`; el prefijo de datos es `MQTW-`.
"""

from __future__ import annotations

import datetime as dt
import uuid

import pytest
import pytest_asyncio
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.audit.models  # noqa: F401
import app.business_units.models  # noqa: F401
import app.lots.models  # noqa: F401
import app.operations.models  # noqa: F401
from app.auth.security import create_access_token
from tests.time_reference import days_ago, recent_event_date

pytestmark = pytest.mark.asyncio

PREFIJO = "MQTW-"


def _token(user_id: int) -> dict:
    return {"Authorization": f"Bearer {create_access_token(data={'sub': str(user_id)})}"}


@pytest_asyncio.fixture
async def esc(test_database_url):
    """Escenario aislado: empresa, usuario con permisos de operaciones, granja, galpón y lote.

    El lote nace con `start_date` hace 30 días para que `recent_event_date()` (hace 7) no
    quede antes de la activación (`BR-06`), y con saldo de apertura para que las salidas
    de aves puedan superar `BR-01`.
    """
    from app.auth.models import Permission, PermissionAction, Role, User
    from app.auth.security import hash_password
    from app.business_units.models import BusinessUnit, CompanyBusinessUnit
    from app.business_units.service import conceder_unidad
    from app.lots.models import OpeningBalance
    from app.masters.models import (BirdTypeEnum, Company, Farm, FarmType, House,
                                    Lot, LotStatus, ProductivePhase)

    motor = create_async_engine(test_database_url)
    datos: dict = {}
    async with async_sessionmaker(motor, expire_on_commit=False)() as s:
        a = Company(name=f"{PREFIJO}A-{uuid.uuid4().hex[:6]}", is_active=True)
        s.add(a)
        await s.flush()

        unidades = {u.code: u for u in (await s.execute(select(BusinessUnit))).scalars()}
        hab = {}
        for code in ("grandparent",):
            fila = CompanyBusinessUnit(company_id=a.id, business_unit_id=unidades[code].id,
                                       is_enabled=True)
            s.add(fila)
            await s.flush()
            hab[code] = fila

        rol = Role(name=f"{PREFIJO}Op-{uuid.uuid4().hex[:6]}", company_id=a.id, is_active=True)
        s.add(rol)
        await s.flush()
        for accion in (PermissionAction.CREATE, PermissionAction.READ,
                       PermissionAction.UPDATE):
            s.add(Permission(role_id=rol.id, module="operations", action=accion,
                             scope_type="company"))
        s.add(Permission(role_id=rol.id, module="lots", action=PermissionAction.READ,
                         scope_type="company"))
        await s.flush()

        operador = User(first_name="OP", last_name="Mqtw",
                        email=f"{PREFIJO}{uuid.uuid4().hex[:8]}@e.test",
                        username=f"{PREFIJO}OP-{uuid.uuid4().hex[:6]}",
                        hashed_password=hash_password("x"), company_id=a.id,
                        role_id=rol.id, is_active=True)
        s.add(operador)
        await s.flush()
        await conceder_unidad(s, user=operador, company_business_unit=hab["grandparent"])

        granja = Farm(company_id=a.id, name=f"{PREFIJO}GRANJA",
                      code=f"{PREFIJO}G-{uuid.uuid4().hex[:4]}",
                      farm_type=FarmType.BREEDING, is_active=True)
        s.add(granja)
        await s.flush()
        galpon = House(farm_id=granja.id, name=f"{PREFIJO}GALPON", capacity=5000,
                       is_active=True)
        s.add(galpon)
        await s.flush()

        fase = (await s.execute(select(ProductivePhase).limit(1))).scalar_one_or_none()
        if fase is None:
            fase = ProductivePhase(name=f"{PREFIJO}F", code=f"{PREFIJO[:3]}{uuid.uuid4().hex[:4]}",
                                   order=1, duration_days=10)
            s.add(fase)
            await s.flush()

        lote = Lot(company_id=a.id, lot_code=f"{PREFIJO}L-{uuid.uuid4().hex[:6]}",
                   bird_type=BirdTypeEnum.GRANDPARENT, status=LotStatus.ACTIVE,
                   farm_id=granja.id, house_id=None,
                   start_date=dt.datetime.combine(days_ago(30), dt.time.min,
                                                  tzinfo=dt.timezone.utc))
        s.add(lote)
        await s.flush()
        s.add(OpeningBalance(lot_id=lote.id, activation_date=days_ago(60),
                             phase_at_activation_id=fase.id,
                             initial_male_count=500, initial_female_count=500,
                             is_manual_activation=True, activated_by_id=operador.id))
        await s.commit()

        datos = {"lote": lote.id, "granja": granja.id, "galpon": galpon.id,
                 "operador": operador.id, "url": test_database_url}
    yield datos

    async with motor.begin() as c:
        p = {"p": f"{PREFIJO}%"}
        for sql in (
            "DELETE FROM user_business_units WHERE user_id IN "
            "(SELECT id FROM users WHERE username LIKE :p)",
            "DELETE FROM audit_logs WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM audit_logs WHERE user_id IN "
            "(SELECT id FROM users WHERE username LIKE :p)",
            "DELETE FROM notifications WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM operational_alerts WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM evidences WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM hatchery_params WHERE event_id IN "
            "(SELECT id FROM operational_events WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p))",
            "DELETE FROM bird_movements WHERE event_id IN "
            "(SELECT id FROM operational_events WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p))",
            "DELETE FROM egg_movements WHERE event_id IN "
            "(SELECT id FROM operational_events WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p))",
            "DELETE FROM inspection_details WHERE event_id IN "
            "(SELECT id FROM operational_events WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p))",
            "DELETE FROM operational_events WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM opening_balances WHERE lot_id IN "
            "(SELECT id FROM lots WHERE lot_code LIKE :p)",
            "DELETE FROM lots WHERE lot_code LIKE :p",
            "DELETE FROM houses WHERE farm_id IN "
            "(SELECT id FROM farms WHERE name LIKE :p)",
            "DELETE FROM farms WHERE name LIKE :p",
            "DELETE FROM company_business_units WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM permissions WHERE role_id IN "
            "(SELECT id FROM roles WHERE name LIKE :p)",
            "DELETE FROM users WHERE username LIKE :p",
            "DELETE FROM roles WHERE name LIKE :p",
            "DELETE FROM companies WHERE name LIKE :p",
        ):
            await c.execute(text(sql), p)
    await motor.dispose()


async def _crear(http_client, esc, cuerpo):
    return await http_client.post("/api/v1/operations",
                                  headers=_token(esc["operador"]), json=cuerpo)


async def _eventos(esc) -> int:
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor)() as s:
            return int((await s.execute(text(
                "SELECT count(*) FROM operational_events WHERE lot_id = :l"),
                {"l": esc["lote"]})).scalar() or 0)
    finally:
        await motor.dispose()


def _salida(esc, fila: dict) -> dict:
    """Cuerpo de una salida de aves con ubicación declarada (la puerta `BR-08` abierta)."""
    return {
        "event_type": "bird_exit", "event_date": recent_event_date(),
        "lot_id": esc["lote"], "farm_id": esc["granja"], "house_id": esc["galpon"],
        "bird_movements": [fila],
    }


async def _codigo_de_cantidad_negativa(http_client, esc) -> int:
    """Código HTTP con el que la app rechaza hoy una `quantity` negativa.

    Es la referencia del contrato: el peso inválido debe recibir exactamente el mismo
    código, sin estrenar un camino de error distinto.
    """
    r = await _crear(http_client, esc, _salida(esc, {"sex": "male", "quantity": -1}))
    assert 400 <= r.status_code < 500, (
        f"Una cantidad negativa debía rechazarse y respondió {r.status_code}: {r.text}")
    return r.status_code


# ── 1 y 2 · salida de aves con peso negativo en machos y en hembras ──────────────

async def test_salida_de_aves_rechaza_peso_negativo_en_machos(http_client, esc):
    """`RP-S1-05B` · el caso reportado: salida con peso `-999` en la fila `male`."""
    codigo = await _codigo_de_cantidad_negativa(http_client, esc)
    antes = await _eventos(esc)

    r = await _crear(http_client, esc, _salida(
        esc, {"sex": "male", "quantity": 10, "avg_weight": -999}))

    assert r.status_code == codigo, (
        f"Salida con avg_weight=-999 en 'male' debía rechazarse como quantity negativa "
        f"({codigo}); respondió {r.status_code}: {r.text}")
    assert await _eventos(esc) == antes, "Un rechazo no deja ninguna fila del evento"


async def test_salida_de_aves_rechaza_peso_negativo_en_hembras(http_client, esc):
    """`RP-S1-05B` · el caso reportado: salida con peso `-999` en la fila `female`."""
    codigo = await _codigo_de_cantidad_negativa(http_client, esc)
    antes = await _eventos(esc)

    r = await _crear(http_client, esc, _salida(
        esc, {"sex": "female", "quantity": 10, "avg_weight": -999}))

    assert r.status_code == codigo, (
        f"Salida con avg_weight=-999 en 'female' debía rechazarse como quantity negativa "
        f"({codigo}); respondió {r.status_code}: {r.text}")
    assert await _eventos(esc) == antes, "Un rechazo no deja ninguna fila del evento"


async def test_salida_de_aves_rechaza_peso_negativo_pequeno(http_client, esc):
    """Un negativo diminuto (`-0.01`) tampoco es un peso: el límite es `>= 0`."""
    codigo = await _codigo_de_cantidad_negativa(http_client, esc)
    antes = await _eventos(esc)

    r = await _crear(http_client, esc, _salida(
        esc, {"sex": "male", "quantity": 10, "avg_weight": -0.01}))

    assert r.status_code == codigo, (
        f"Salida con avg_weight=-0.01 debía rechazarse ({codigo}); "
        f"respondió {r.status_code}: {r.text}")
    assert await _eventos(esc) == antes


# ── 4 · peso no finito (cuerpo CRUDO: el parser de Python acepta NaN/Infinity) ────

@pytest.mark.parametrize("literal", ["NaN", "Infinity", "-Infinity"])
async def test_salida_de_aves_rechaza_peso_no_finito(http_client, esc, literal):
    """`NaN` e `Infinity` no son JSON estándar, pero el parser los admite; no son pesos."""
    antes = await _eventos(esc)
    cuerpo = (
        '{"event_type": "bird_exit",'
        f' "event_date": "{recent_event_date()}",'
        f' "lot_id": {esc["lote"]}, "farm_id": {esc["granja"]}, "house_id": {esc["galpon"]},'
        ' "bird_movements": [{"sex": "male", "quantity": 10, "avg_weight": '
        f'{literal}' + '}]}'
    )
    cabeceras = {**_token(esc["operador"]), "content-type": "application/json"}
    r = await http_client.post("/api/v1/operations", headers=cabeceras, content=cuerpo)

    assert 400 <= r.status_code < 500, (
        f"Salida con avg_weight={literal} debía rechazarse; "
        f"respondió {r.status_code}: {r.text}")
    assert await _eventos(esc) == antes


# ── 5 · controles verdes HOY: 0, positivo y ausente ──────────────────────────────

@pytest.mark.parametrize("peso", [0, 2500.5, None])
async def test_salida_de_aves_acepta_peso_cero_positivo_y_ausente(http_client, esc, peso):
    """Controles del contrato: `0` y positivos pasan; ausente sigue siendo peso desconocido."""
    fila: dict = {"sex": "male", "quantity": 10}
    if peso is not None:
        fila["avg_weight"] = peso

    r = await _crear(http_client, esc, _salida(esc, fila))
    assert r.status_code == 201, (
        f"Salida con avg_weight={peso!r} debe aceptarse; respondió {r.status_code}: {r.text}")

    detalle = await http_client.get(f"/api/v1/operations/{r.json()['id']}",
                                    headers=_token(esc["operador"]))
    assert detalle.status_code == 200, detalle.text
    guardado = detalle.json()["bird_movements"][0]["avg_weight"]
    if peso is None:
        assert guardado is None
    else:
        assert guardado == peso, "El peso se persiste sin redondear ni transformar"


# ── 6 · recolección de huevos ────────────────────────────────────────────────────

async def test_recoleccion_de_huevos_rechaza_peso_negativo(http_client, esc):
    """`EggMovementSchema.avg_weight` también es peso promedio de un movimiento."""
    probe = await _crear(http_client, esc, {
        "event_type": "egg_collection", "event_date": recent_event_date(),
        "lot_id": esc["lote"], "farm_id": esc["granja"], "house_id": esc["galpon"],
        "egg_movements": [{"egg_type": "fertile", "quantity": -1}],
    })
    assert 400 <= probe.status_code < 500, (
        f"Una cantidad negativa debía rechazarse; respondió {probe.status_code}: {probe.text}")
    antes = await _eventos(esc)

    r = await _crear(http_client, esc, {
        "event_type": "egg_collection", "event_date": recent_event_date(),
        "lot_id": esc["lote"], "farm_id": esc["granja"], "house_id": esc["galpon"],
        "egg_movements": [{"egg_type": "fertile", "quantity": 10, "avg_weight": -1}],
    })

    assert r.status_code == probe.status_code, (
        f"Recolección con avg_weight=-1 debía rechazarse ({probe.status_code}); "
        f"respondió {r.status_code}: {r.text}")
    assert await _eventos(esc) == antes


async def test_recoleccion_de_huevos_acepta_peso_positivo(http_client, esc):
    """Control verde hoy: un peso positivo en gramos se acepta y se conserva."""
    r = await _crear(http_client, esc, {
        "event_type": "egg_collection", "event_date": recent_event_date(),
        "lot_id": esc["lote"], "farm_id": esc["granja"], "house_id": esc["galpon"],
        "egg_movements": [{"egg_type": "fertile", "quantity": 10, "avg_weight": 60.5}],
    })
    assert r.status_code == 201, (
        f"Recolección con avg_weight=60.5 debe aceptarse; respondió {r.status_code}: {r.text}")

    detalle = await http_client.get(f"/api/v1/operations/{r.json()['id']}",
                                    headers=_token(esc["operador"]))
    assert detalle.status_code == 200, detalle.text
    assert detalle.json()["egg_movements"][0]["avg_weight"] == 60.5
