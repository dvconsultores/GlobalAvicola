"""`GA-UAT-BREEDER` · S2 · los galpones son de la empresa de **su granja**.

Hermano de `test_uat_breeder_hatchery_s2_masters_tenancy.py`. `houses` no tiene columna
`company_id`: pertenece a una granja (`farm_id` → `Farm`, que sí la tiene). Es la misma
clase de defecto que se corrigió para `incubators` y `hatchers`: `MasterService.
_apply_company_filter` solo acotaba los modelos con `company_id`, así que el listado
genérico de `/masters/houses` —y su detalle, edición y baja— devolvía y operaba galpones de
**otra** empresa.

Regla correcta: un galpón es de la empresa de su granja, y el de otra empresa se comporta
como **inexistente** (`BR-07`, anti-enumeración): ausente del listado y 404 en detalle,
edición y baja.

El endpoint propio `GET /masters/farms/{farm_id}/houses` ya validaba la granja y no se toca
aquí.

Escenario (prefijo `MQTH-`):
    empresa A · empresa B
    cada una con una granja (`Farm`) y, en ella, un galpón (`House`)
    actor A: `masters` read/update/delete · empresa A · **no** super administrador
"""
from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.audit.models  # noqa: F401
import app.business_units.models  # noqa: F401
from app.auth.security import create_access_token

pytestmark = pytest.mark.asyncio

PREFIJO = "MQTH-"


def _token(user_id: int, company_id: int | None = None) -> dict:
    datos: dict = {"sub": str(user_id)}
    if company_id is not None:
        datos["company_id"] = company_id
    return {"Authorization": f"Bearer {create_access_token(data=datos)}"}


@pytest_asyncio.fixture
async def esc(test_database_url):
    """Dos empresas con granja y galpón propios, y un actor de la empresa A.

    ```
    Empresa A   granja A + galpón A
    Empresa B   granja B + galpón B
    ACTOR_A     masters:read/update/delete · empresa A · NO super administrador
    ```
    """
    from app.auth.models import Permission, PermissionAction, Role, User
    from app.auth.security import hash_password
    from app.masters.models import Company, Farm, House

    motor = create_async_engine(test_database_url)
    async with async_sessionmaker(motor, expire_on_commit=False)() as s:
        a = Company(name=f"{PREFIJO}A-{uuid.uuid4().hex[:6]}", is_active=True)
        b = Company(name=f"{PREFIJO}B-{uuid.uuid4().hex[:6]}", is_active=True)
        s.add_all([a, b])
        await s.flush()

        rol = Role(name=f"{PREFIJO}Maestros-{uuid.uuid4().hex[:6]}", company_id=a.id, is_active=True)
        s.add(rol)
        await s.flush()
        for accion in (PermissionAction.READ, PermissionAction.UPDATE, PermissionAction.DELETE):
            s.add(Permission(role_id=rol.id, module="masters", action=accion, scope_type="company"))
        await s.flush()

        actor_a = User(first_name="ACTORA", last_name="Mqth",
                       email=f"{PREFIJO}{uuid.uuid4().hex[:8]}@globalavicola.com",
                       username=f"{PREFIJO}ACTORA-{uuid.uuid4().hex[:6]}",
                       hashed_password=hash_password("x1234567"),
                       company_id=a.id, role_id=rol.id, is_active=True)
        s.add(actor_a)
        await s.flush()

        granja_a = Farm(company_id=a.id, name=f"{PREFIJO}GRANJA-A-{uuid.uuid4().hex[:4]}",
                        code=f"{PREFIJO}GA-{uuid.uuid4().hex[:4]}", is_active=True)
        granja_b = Farm(company_id=b.id, name=f"{PREFIJO}GRANJA-B-{uuid.uuid4().hex[:4]}",
                        code=f"{PREFIJO}GB-{uuid.uuid4().hex[:4]}", is_active=True)
        s.add_all([granja_a, granja_b])
        await s.flush()

        galpon_a = House(farm_id=granja_a.id, name=f"{PREFIJO}GALP-A-{uuid.uuid4().hex[:4]}",
                         is_active=True)
        galpon_b = House(farm_id=granja_b.id, name=f"{PREFIJO}GALP-B-{uuid.uuid4().hex[:4]}",
                         is_active=True)
        s.add_all([galpon_a, galpon_b])
        await s.flush()
        await s.commit()

        datos = {
            "url": test_database_url, "a": a.id, "b": b.id, "actor_a": actor_a.id,
            "granja_a": granja_a.id, "granja_b": granja_b.id,
            "galpon_a": galpon_a.id, "galpon_b": galpon_b.id,
            "nombre_galpon_a": galpon_a.name, "nombre_galpon_b": galpon_b.name,
        }
    yield datos

    async with motor.begin() as c:
        p = {"p": f"{PREFIJO}%"}
        for sql in (
            "DELETE FROM audit_logs WHERE company_id IN (SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM audit_logs WHERE user_id IN (SELECT id FROM users WHERE username LIKE :p)",
            "DELETE FROM houses WHERE name LIKE :p",
            "DELETE FROM farms WHERE name LIKE :p",
            "DELETE FROM permissions WHERE role_id IN (SELECT id FROM roles WHERE name LIKE :p)",
            "DELETE FROM users WHERE username LIKE :p",
            "DELETE FROM roles WHERE name LIKE :p",
            "DELETE FROM companies WHERE name LIKE :p",
        ):
            await c.execute(text(sql), p)
    await motor.dispose()


async def _galpon(esc, item_id: int):
    """Fila cruda de un galpón: `(name, is_active)`, sin pasar por la API."""
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor)() as s:
            return (await s.execute(
                text("SELECT name, is_active FROM houses WHERE id = :i"), {"i": item_id})).first()
    finally:
        await motor.dispose()


# ══════════════════════════════════════════════════════════════════════════════
#  Listado genérico — el galpón de la empresa ajena no aparece
# ══════════════════════════════════════════════════════════════════════════════

async def test_listado_de_galpones_solo_de_la_empresa_del_actor(http_client, esc):
    """El galpón es de la empresa de su granja, no una fila sin inquilino."""
    r = await http_client.get("/api/v1/masters/houses?limit=100",
                              headers=_token(esc["actor_a"]))
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    ids = {i["id"] for i in cuerpo}
    nombres = {i["name"] for i in cuerpo}

    assert esc["galpon_a"] in ids, "el actor debe ver su propio galpón"
    assert esc["nombre_galpon_a"] in nombres, "el actor debe ver su propio galpón"
    assert esc["galpon_b"] not in ids, "fuga de inquilino: apareció el galpón de la empresa B"
    assert esc["nombre_galpon_b"] not in nombres, "fuga de inquilino: nombre del galpón de B"
    assert esc["nombre_galpon_b"] not in r.text, "viajó el galpón de la empresa B"


# ══════════════════════════════════════════════════════════════════════════════
#  Detalle, edición y baja por identificador — el galpón ajeno es inexistente
# ══════════════════════════════════════════════════════════════════════════════

async def test_detalle_edicion_y_baja_de_galpon_ajeno_dan_404(http_client, esc):
    """`IDOR` de inquilino sobre un galpón: conocer el id no lo abre."""
    cabecera = _token(esc["actor_a"])
    intento = f"{PREFIJO}GALP-B-TOCADO-{uuid.uuid4().hex[:4]}"

    r = await http_client.get(f"/api/v1/masters/houses/{esc['galpon_b']}", headers=cabecera)
    assert r.status_code == 404, ("detalle de galpón ajeno", r.status_code, r.text[:200])

    r = await http_client.put(f"/api/v1/masters/houses/{esc['galpon_b']}", headers=cabecera,
                              json={"name": intento})
    assert r.status_code == 404, ("edición de galpón ajeno", r.status_code, r.text[:200])

    r = await http_client.delete(f"/api/v1/masters/houses/{esc['galpon_b']}", headers=cabecera)
    assert r.status_code == 404, ("baja de galpón ajeno", r.status_code, r.text[:200])

    fila = await _galpon(esc, esc["galpon_b"])
    assert fila is not None, "el galpón de B no puede desaparecer"
    assert fila.name == esc["nombre_galpon_b"], f"el nombre del galpón de B cambió: {fila.name}"
    assert fila.is_active is True, "el galpón de B quedó dado de baja"


# ══════════════════════════════════════════════════════════════════════════════
#  Control positivo — lo propio sí se abre y se edita (prueba del montaje)
# ══════════════════════════════════════════════════════════════════════════════

async def test_control_positivo_el_actor_opera_sus_propios_galpones(http_client, esc):
    """Si esto falla, el escenario está mal montado y el rojo de arriba no dice nada."""
    cabecera = _token(esc["actor_a"])
    r = await http_client.get(f"/api/v1/masters/houses/{esc['galpon_a']}", headers=cabecera)
    assert r.status_code == 200, r.text
    assert r.json()["name"] == esc["nombre_galpon_a"]

    nuevo = f"{PREFIJO}GALP-A-RENOMBRADO-{uuid.uuid4().hex[:4]}"
    r = await http_client.put(f"/api/v1/masters/houses/{esc['galpon_a']}", headers=cabecera,
                              json={"name": nuevo})
    assert r.status_code == 200, r.text
    assert r.json()["name"] == nuevo
    assert r.json()["farm_id"] == esc["granja_a"]
