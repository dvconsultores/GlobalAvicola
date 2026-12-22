"""`GA-UAT-BREEDER` · S2 · las máquinas de planta son de la empresa de **su planta**.

`incubators` y `hatchers` no tienen columna `company_id`: pertenecen a una planta
(`hatchery_id` → `Hatchery`, que sí la tiene). `MasterService._apply_company_filter`
solo acota cuando el modelo tiene `company_id`, así que hoy el listado genérico de
`/masters/incubators` y `/masters/hatchers` —y su detalle, edición y baja— devuelve y
opera máquinas de **otra** empresa.

Regla correcta: una máquina es de la empresa de su planta, y la de otra empresa se
comporta como **inexistente** (`BR-07`, anti-enumeración): ausente del listado y 404
en detalle, edición y baja.

Escenario (prefijo `MQTN-`):
    empresa A · empresa B
    cada una con una planta (`Hatchery`) y, en ella, una incubadora (`Incubator`) y
    una nacedora (`Hatcher`)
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

PREFIJO = "MQTN-"


def _token(user_id: int, company_id: int | None = None) -> dict:
    datos: dict = {"sub": str(user_id)}
    if company_id is not None:
        datos["company_id"] = company_id
    return {"Authorization": f"Bearer {create_access_token(data=datos)}"}


@pytest_asyncio.fixture
async def esc(test_database_url):
    """Dos empresas con planta y máquinas propias, y un actor de la empresa A.

    ```
    Empresa A   planta A + incubadora A + nacedora A
    Empresa B   planta B + incubadora B + nacedora B
    ACTOR_A     masters:read/update/delete · empresa A · NO super administrador
    ```
    """
    from app.auth.models import Permission, PermissionAction, Role, User
    from app.auth.security import hash_password
    from app.masters.models import Company, Hatcher, Hatchery, Incubator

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

        actor_a = User(first_name="ACTORA", last_name="Mqtn",
                       email=f"{PREFIJO}{uuid.uuid4().hex[:8]}@globalavicola.com",
                       username=f"{PREFIJO}ACTORA-{uuid.uuid4().hex[:6]}",
                       hashed_password=hash_password("x1234567"),
                       company_id=a.id, role_id=rol.id, is_active=True)
        s.add(actor_a)
        await s.flush()

        planta_a = Hatchery(company_id=a.id, name=f"{PREFIJO}PLANTA-A-{uuid.uuid4().hex[:4]}",
                            code=f"{PREFIJO}PA-{uuid.uuid4().hex[:4]}", is_active=True)
        planta_b = Hatchery(company_id=b.id, name=f"{PREFIJO}PLANTA-B-{uuid.uuid4().hex[:4]}",
                            code=f"{PREFIJO}PB-{uuid.uuid4().hex[:4]}", is_active=True)
        s.add_all([planta_a, planta_b])
        await s.flush()

        inc_a = Incubator(hatchery_id=planta_a.id, name=f"{PREFIJO}INC-A-{uuid.uuid4().hex[:4]}",
                          is_active=True)
        inc_b = Incubator(hatchery_id=planta_b.id, name=f"{PREFIJO}INC-B-{uuid.uuid4().hex[:4]}",
                          is_active=True)
        nac_a = Hatcher(hatchery_id=planta_a.id, name=f"{PREFIJO}NAC-A-{uuid.uuid4().hex[:4]}",
                        is_active=True)
        nac_b = Hatcher(hatchery_id=planta_b.id, name=f"{PREFIJO}NAC-B-{uuid.uuid4().hex[:4]}",
                        is_active=True)
        s.add_all([inc_a, inc_b, nac_a, nac_b])
        await s.flush()
        await s.commit()

        datos = {
            "url": test_database_url, "a": a.id, "b": b.id, "actor_a": actor_a.id,
            "planta_a": planta_a.id, "planta_b": planta_b.id,
            "inc_a": inc_a.id, "inc_b": inc_b.id,
            "nac_a": nac_a.id, "nac_b": nac_b.id,
            "nombre_inc_a": inc_a.name, "nombre_inc_b": inc_b.name,
            "nombre_nac_a": nac_a.name, "nombre_nac_b": nac_b.name,
        }
    yield datos

    async with motor.begin() as c:
        p = {"p": f"{PREFIJO}%"}
        for sql in (
            "DELETE FROM audit_logs WHERE company_id IN (SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM audit_logs WHERE user_id IN (SELECT id FROM users WHERE username LIKE :p)",
            "DELETE FROM incubators WHERE name LIKE :p",
            "DELETE FROM hatchers WHERE name LIKE :p",
            "DELETE FROM hatcheries WHERE name LIKE :p",
            "DELETE FROM permissions WHERE role_id IN (SELECT id FROM roles WHERE name LIKE :p)",
            "DELETE FROM users WHERE username LIKE :p",
            "DELETE FROM roles WHERE name LIKE :p",
            "DELETE FROM companies WHERE name LIKE :p",
        ):
            await c.execute(text(sql), p)
    await motor.dispose()


async def _maquina(esc, tabla: str, item_id: int):
    """Fila cruda de una máquina: `(name, is_active)`, sin pasar por la API."""
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor)() as s:
            return (await s.execute(
                text(f"SELECT name, is_active FROM {tabla} WHERE id = :i"), {"i": item_id})).first()
    finally:
        await motor.dispose()


# ══════════════════════════════════════════════════════════════════════════════
#  Listados genéricos — la máquina de la empresa ajena no aparece
# ══════════════════════════════════════════════════════════════════════════════

async def test_listado_de_incubadoras_solo_de_la_empresa_del_actor(http_client, esc):
    """La incubadora es de la empresa de su planta, no una fila sin inquilino."""
    r = await http_client.get("/api/v1/masters/incubators?limit=100",
                              headers=_token(esc["actor_a"]))
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    ids = {i["id"] for i in cuerpo}
    nombres = {i["name"] for i in cuerpo}

    assert esc["inc_a"] in ids, "el actor debe ver su propia incubadora"
    assert esc["nombre_inc_a"] in nombres, "el actor debe ver su propia incubadora"
    assert esc["inc_b"] not in ids, "fuga de inquilino: apareció la incubadora de la empresa B"
    assert esc["nombre_inc_b"] not in nombres, "fuga de inquilino: nombre de la incubadora de B"
    assert esc["nombre_inc_b"] not in r.text, "viajó la incubadora de la empresa B"


async def test_listado_de_nacedoras_solo_de_la_empresa_del_actor(http_client, esc):
    """Ídem para `hatchers`."""
    r = await http_client.get("/api/v1/masters/hatchers?limit=100",
                              headers=_token(esc["actor_a"]))
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    ids = {i["id"] for i in cuerpo}
    nombres = {i["name"] for i in cuerpo}

    assert esc["nac_a"] in ids, "el actor debe ver su propia nacedora"
    assert esc["nombre_nac_a"] in nombres, "el actor debe ver su propia nacedora"
    assert esc["nac_b"] not in ids, "fuga de inquilino: apareció la nacedora de la empresa B"
    assert esc["nombre_nac_b"] not in nombres, "fuga de inquilino: nombre de la nacedora de B"
    assert esc["nombre_nac_b"] not in r.text, "viajó la nacedora de la empresa B"


# ══════════════════════════════════════════════════════════════════════════════
#  Detalle, edición y baja por identificador — la máquina ajena es inexistente
# ══════════════════════════════════════════════════════════════════════════════

async def test_detalle_edicion_y_baja_de_incubadora_ajena_dan_404(http_client, esc):
    """`IDOR` de inquilino sobre una incubadora: conocer el id no la abre."""
    cabecera = _token(esc["actor_a"])
    intento = f"{PREFIJO}INC-B-TOCADA-{uuid.uuid4().hex[:4]}"

    r = await http_client.get(f"/api/v1/masters/incubators/{esc['inc_b']}", headers=cabecera)
    assert r.status_code == 404, ("detalle de incubadora ajena", r.status_code, r.text[:200])

    r = await http_client.put(f"/api/v1/masters/incubators/{esc['inc_b']}", headers=cabecera,
                              json={"name": intento})
    assert r.status_code == 404, ("edición de incubadora ajena", r.status_code, r.text[:200])

    r = await http_client.delete(f"/api/v1/masters/incubators/{esc['inc_b']}", headers=cabecera)
    assert r.status_code == 404, ("baja de incubadora ajena", r.status_code, r.text[:200])

    fila = await _maquina(esc, "incubators", esc["inc_b"])
    assert fila is not None, "la incubadora de B no puede desaparecer"
    assert fila.name == esc["nombre_inc_b"], f"el nombre de la incubadora de B cambió: {fila.name}"
    assert fila.is_active is True, "la incubadora de B quedó dada de baja"


async def test_detalle_edicion_y_baja_de_nacedora_ajena_dan_404(http_client, esc):
    """Ídem sobre una nacedora."""
    cabecera = _token(esc["actor_a"])
    intento = f"{PREFIJO}NAC-B-TOCADA-{uuid.uuid4().hex[:4]}"

    r = await http_client.get(f"/api/v1/masters/hatchers/{esc['nac_b']}", headers=cabecera)
    assert r.status_code == 404, ("detalle de nacedora ajena", r.status_code, r.text[:200])

    r = await http_client.put(f"/api/v1/masters/hatchers/{esc['nac_b']}", headers=cabecera,
                              json={"name": intento})
    assert r.status_code == 404, ("edición de nacedora ajena", r.status_code, r.text[:200])

    r = await http_client.delete(f"/api/v1/masters/hatchers/{esc['nac_b']}", headers=cabecera)
    assert r.status_code == 404, ("baja de nacedora ajena", r.status_code, r.text[:200])

    fila = await _maquina(esc, "hatchers", esc["nac_b"])
    assert fila is not None, "la nacedora de B no puede desaparecer"
    assert fila.name == esc["nombre_nac_b"], f"el nombre de la nacedora de B cambió: {fila.name}"
    assert fila.is_active is True, "la nacedora de B quedó dada de baja"


# ══════════════════════════════════════════════════════════════════════════════
#  Control positivo — lo propio sí se abre y se edita (prueba del montaje)
# ══════════════════════════════════════════════════════════════════════════════

async def test_control_positivo_el_actor_opera_sus_propias_maquinas(http_client, esc):
    """Si esto falla, el escenario está mal montado y el rojo de arriba no dice nada."""
    cabecera = _token(esc["actor_a"])
    r = await http_client.get(f"/api/v1/masters/incubators/{esc['inc_a']}", headers=cabecera)
    assert r.status_code == 200, r.text
    assert r.json()["name"] == esc["nombre_inc_a"]

    nuevo = f"{PREFIJO}INC-A-RENOMBRADA-{uuid.uuid4().hex[:4]}"
    r = await http_client.put(f"/api/v1/masters/incubators/{esc['inc_a']}", headers=cabecera,
                              json={"name": nuevo})
    assert r.status_code == 200, r.text
    assert r.json()["name"] == nuevo
    assert r.json()["hatchery_id"] == esc["planta_a"]


# ══════════════════════════════════════════════════════════════════════════════
#  Por planta — las nacedoras de una planta, y la planta ajena es inexistente
# ══════════════════════════════════════════════════════════════════════════════

async def test_nacedoras_por_planta_devuelve_solo_las_de_esa_planta(http_client, esc):
    """`GET /masters/hatcheries/{id}/hatchers`, hermano del de incubadoras."""
    cabecera = _token(esc["actor_a"])
    r = await http_client.get(f"/api/v1/masters/hatcheries/{esc['planta_a']}/hatchers",
                              headers=cabecera)
    assert r.status_code == 200, ("falta o falla el listado de nacedoras por planta",
                                  r.status_code, r.text[:200])
    ids = {h["id"] for h in r.json()}
    assert ids == {esc["nac_a"]}, f"la planta A debe traer solo su nacedora: {ids}"

    r = await http_client.get(f"/api/v1/masters/hatcheries/{esc['planta_b']}/hatchers",
                              headers=cabecera)
    assert r.status_code == 404, ("planta ajena = inexistente", r.status_code, r.text[:200])


async def test_incubadoras_por_planta_de_planta_ajena_da_404(http_client, esc):
    """Control del endpoint hermano: la planta de B no es alcanzable desde A."""
    r = await http_client.get(f"/api/v1/masters/hatcheries/{esc['planta_b']}/incubators",
                              headers=_token(esc["actor_a"]))
    assert r.status_code == 404, (r.status_code, r.text[:200])
