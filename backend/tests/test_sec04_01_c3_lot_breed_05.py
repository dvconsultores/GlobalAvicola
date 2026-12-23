"""`SEC-04-01` · C-3 — la raza (`breed_id`) del lote se valida al crear y al cambiar.

`breeds` es un catálogo **global de plataforma** (`app/masters/models.py::Breed`, sin
`company_id`, con `is_active`; tras `C-1` solo lo escribe la autoridad global). Por eso la
comprobación no puede pasar por `verificar_catalogo_de_empresa` —exige columna
`company_id`— y se escribe con el mismo contrato de error que el resto de referencias del
lote (`R-203` / `GA-FE-06-A` / `OD-21`):

```
BR-07   el id no existe            → «Raza no encontrado»  (400)
BR-07   la raza está dada de baja  → «Raza inactiva»       (400)
```

En HEAD, `lots/service.py` pasaba `breed_id=data.breed_id` sin comprobación alguna: un id
inexistente rompía contra la clave foránea `lots.breed_id → breeds.id` (500) y una raza
dada de baja se aceptaba como referencia nueva.

Semántica `OD-21` — **cambiar la referencia es una referencia nueva**; omitir el campo,
reenviar el mismo id (aunque la raza esté hoy inactiva) o despejar a `null` **no** lo es:
la historia se conserva, igual que con `area_id`.

```
Empresa A   granja A1 · galpón A1 · rol de lotes · unidad `broiler` habilitada
GLOBAL      raza_activa · raza_alt (activa) · raza_inactiva (dada de baja lógica)
```

PREFIJO `SEC5C3-`.
"""
from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.audit.models  # noqa: F401
import app.business_units.models  # noqa: F401
import app.corrections.models  # noqa: F401
import app.lots.models  # noqa: F401
import app.operations.models  # noqa: F401
import app.review.models  # noqa: F401
from app.auth.security import create_access_token

pytestmark = pytest.mark.asyncio

PREFIJO = "SEC5C3-"

#: Id que no existe en `breeds`: la FK debía estallar en el `flush` (500 en HEAD).
ID_INEXISTENTE = 2147483000


def _token(user_id: int) -> dict:
    return {"Authorization": f"Bearer {create_access_token(data={'sub': str(user_id)})}"}


@pytest_asyncio.fixture
async def esc(test_database_url):
    """Empresa A con lo mínimo para dar de alta un lote, y tres razas globales.

    Las razas se crean **directamente en BD** (SQL/ORM) porque la API de razas exige
    autoridad global desde `SEC-04-01` · C-1 (`test_sec04_01_shared_catalogs_05.py`).
    """
    from app.auth.models import Permission, PermissionAction, Role, User
    from app.auth.security import hash_password
    from app.business_units.models import CompanyBusinessUnit, BusinessUnit
    from app.business_units.service import conceder_unidad
    from app.masters.models import Breed, Company, Farm, House

    motor = create_async_engine(test_database_url)
    async with async_sessionmaker(motor, expire_on_commit=False)() as s:
        a = Company(name=f"{PREFIJO}A-{uuid.uuid4().hex[:6]}", is_active=True)
        s.add(a)
        await s.flush()

        unidades = {u.code: u for u in (await s.execute(
            select(BusinessUnit))).scalars()}
        hab_a = CompanyBusinessUnit(company_id=a.id,
                                    business_unit_id=unidades["broiler"].id,
                                    is_enabled=True)
        s.add(hab_a)
        await s.flush()

        rol_a = Role(name=f"{PREFIJO}Lotes-{uuid.uuid4().hex[:6]}",
                     company_id=a.id, is_active=True)
        s.add(rol_a)
        await s.flush()
        for accion in (PermissionAction.CREATE, PermissionAction.UPDATE,
                       PermissionAction.READ):
            s.add(Permission(role_id=rol_a.id, module="lots", action=accion,
                             scope_type="company"))
        u_a = User(first_name="Sec5C3", last_name="Lotes",
                   email=f"{PREFIJO}{uuid.uuid4().hex[:8]}@e.test",
                   username=f"{PREFIJO}u-{uuid.uuid4().hex[:6]}",
                   hashed_password=hash_password("x"), company_id=a.id,
                   role_id=rol_a.id, is_active=True)
        s.add(u_a)
        await s.flush()
        await conceder_unidad(s, user=u_a, company_business_unit=hab_a)

        farm_a1 = Farm(company_id=a.id, name=f"{PREFIJO}FA1-{uuid.uuid4().hex[:5]}")
        s.add(farm_a1)
        await s.flush()
        house_a1 = House(farm_id=farm_a1.id, name=f"{PREFIJO}HA1")
        s.add(house_a1)
        await s.flush()

        hexa = uuid.uuid4().hex[:6]
        raza_activa = Breed(name=f"{PREFIJO}RAZA-ACT-{hexa}", genetic_line_id=None,
                            is_active=True)
        raza_alt = Breed(name=f"{PREFIJO}RAZA-ALT-{hexa}", genetic_line_id=None,
                         is_active=True)
        raza_inactiva = Breed(name=f"{PREFIJO}RAZA-BAJA-{hexa}", genetic_line_id=None,
                              is_active=False)
        s.add_all([raza_activa, raza_alt, raza_inactiva])
        await s.flush()
        await s.commit()

        datos = {"url": test_database_url, "a": a.id, "u_a": u_a.id,
                 "farm_a1": farm_a1.id, "house_a1": house_a1.id,
                 "raza_activa": raza_activa.id, "raza_alt": raza_alt.id,
                 "raza_inactiva": raza_inactiva.id}
    yield datos

    async with motor.begin() as c:
        p = {"p": f"{PREFIJO}%"}
        for sql in (
            # `audit_logs.lot_id` referencia a `lots`: primero el rastro.
            "DELETE FROM audit_logs WHERE lot_id IN (SELECT id FROM lots WHERE lot_code LIKE :p)",
            "DELETE FROM lots WHERE lot_code LIKE :p",
            "DELETE FROM audit_logs WHERE company_id IN (SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM audit_logs WHERE user_id IN (SELECT id FROM users WHERE username LIKE :p)",
            "DELETE FROM breeds WHERE name LIKE :p",
            "DELETE FROM houses WHERE farm_id IN (SELECT id FROM farms WHERE name LIKE :p)",
            "DELETE FROM farms WHERE name LIKE :p",
            "DELETE FROM user_business_units WHERE user_id IN (SELECT id FROM users WHERE username LIKE :p)",
            "DELETE FROM company_business_units WHERE company_id IN (SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM permissions WHERE role_id IN (SELECT id FROM roles WHERE name LIKE :p)",
            "DELETE FROM users WHERE username LIKE :p",
            "DELETE FROM roles WHERE name LIKE :p",
            "DELETE FROM companies WHERE name LIKE :p",
        ):
            await c.execute(text(sql), p)
    await motor.dispose()


# ══════════════════════════════════════════════════════════════════════════════
#  Helpers — SQL crudo, sin pasar por la API
# ══════════════════════════════════════════════════════════════════════════════

async def _valor(esc, sql: str, **params):
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor)() as s:
            return (await s.execute(text(sql), params)).scalar()
    finally:
        await motor.dispose()


async def _ejecutar(esc, sql: str, **params) -> None:
    motor = create_async_engine(esc["url"])
    try:
        async with motor.begin() as c:
            await c.execute(text(sql), params)
    finally:
        await motor.dispose()


async def _cuenta_lotes(esc) -> int:
    return int(await _valor(
        esc, "SELECT count(*) FROM lots WHERE company_id = :a", a=esc["a"]) or 0)


async def _lote(http_client, esc, **extra):
    cuerpo = {
        "farm_id": esc["farm_a1"], "house_id": esc["house_a1"],
        "lot_code": f"{PREFIJO}{uuid.uuid4().hex[:10]}",
        "bird_type": "broiler", "sex": "mixed",
    }
    cuerpo.update(extra)
    return await http_client.post("/api/v1/lots", headers=_token(esc["u_a"]),
                                  json=cuerpo)


async def _breed_id_en_bd(esc, lot_id: int):
    return await _valor(esc, "SELECT breed_id FROM lots WHERE id = :i", i=lot_id)


# ══════════════════════════════════════════════════════════════════════════════
#  ALTA
# ══════════════════════════════════════════════════════════════════════════════

async def test_c3_01_alta_con_raza_global_activa_guarda_la_raza(http_client, esc):
    """(a) Control: la raza de plataforma activa se acepta y queda en el lote."""
    r = await _lote(http_client, esc, breed_id=esc["raza_activa"])
    assert r.status_code == 201, r.text[:300]
    assert r.json()["breed_id"] == esc["raza_activa"], r.text[:300]
    assert await _breed_id_en_bd(esc, r.json()["id"]) == esc["raza_activa"]


async def test_c3_02_alta_sin_raza_sigue_siendo_valida(http_client, esc):
    """(b) Control: `breed_id` es opcional; omitirlo no valida nada."""
    r = await _lote(http_client, esc)
    assert r.status_code == 201, r.text[:300]
    assert r.json()["breed_id"] is None, r.text[:300]


async def test_c3_03_alta_con_raza_inexistente_es_400_y_nada_persiste(http_client, esc):
    """(c) RED en HEAD: la FK estalla en el `flush` (500) en vez de un `400` `BR-07`."""
    antes = await _cuenta_lotes(esc)
    r = await _lote(http_client, esc, breed_id=ID_INEXISTENTE)
    assert r.status_code == 400, (r.status_code, r.text[:300])
    assert r.json().get("detail") == "Raza no encontrado", r.text[:300]
    assert r.json().get("rule") == "BR-07", r.text[:300]
    assert await _cuenta_lotes(esc) == antes, "cero filas creadas"


async def test_c3_04_alta_con_raza_dada_de_baja_es_400(http_client, esc):
    """(d) RED en HEAD: la raza inactiva se aceptaba como referencia nueva (`201`)."""
    antes = await _cuenta_lotes(esc)
    r = await _lote(http_client, esc, breed_id=esc["raza_inactiva"])
    assert r.status_code == 400, (r.status_code, r.text[:300])
    assert r.json().get("detail") == "Raza inactiva", r.text[:300]
    assert r.json().get("rule") == "BR-07", r.text[:300]
    assert await _cuenta_lotes(esc) == antes, "cero filas creadas"


# ══════════════════════════════════════════════════════════════════════════════
#  EDICIÓN
# ══════════════════════════════════════════════════════════════════════════════

async def _lote_con_raza(http_client, esc, breed_id):
    creado = await _lote(http_client, esc, breed_id=breed_id)
    assert creado.status_code == 201, creado.text[:300]
    return creado.json()["id"]


async def test_c3_05_edicion_a_raza_inexistente_conserva_la_raza_previa(http_client, esc):
    """(e) RED en HEAD: el `PUT` con un id inventado llegaba al `UPDATE` (500)."""
    lote_id = await _lote_con_raza(http_client, esc, esc["raza_activa"])

    r = await http_client.put(f"/api/v1/lots/{lote_id}", headers=_token(esc["u_a"]),
                              json={"breed_id": ID_INEXISTENTE})
    assert r.status_code == 400, (r.status_code, r.text[:300])
    assert r.json().get("detail") == "Raza no encontrado", r.text[:300]
    assert r.json().get("rule") == "BR-07", r.text[:300]
    assert await _breed_id_en_bd(esc, lote_id) == esc["raza_activa"], (
        "el lote perdió su raza")


async def test_c3_06_edicion_a_raza_inactiva_es_400(http_client, esc):
    """(f) RED en HEAD: cambiar a una raza dada de baja era una referencia nueva válida."""
    lote_id = await _lote_con_raza(http_client, esc, esc["raza_activa"])

    r = await http_client.put(f"/api/v1/lots/{lote_id}", headers=_token(esc["u_a"]),
                              json={"breed_id": esc["raza_inactiva"]})
    assert r.status_code == 400, (r.status_code, r.text[:300])
    assert r.json().get("detail") == "Raza inactiva", r.text[:300]
    assert r.json().get("rule") == "BR-07", r.text[:300]
    assert await _breed_id_en_bd(esc, lote_id) == esc["raza_activa"], (
        "el lote perdió su raza")


async def test_c3_07_edicion_reenviando_la_misma_raza_ya_inactiva_es_200(http_client, esc):
    """(g) `OD-21`: reenviar el **mismo** id no es referencia nueva — la historia se
    conserva aunque la raza se haya dado de baja después."""
    lote_id = await _lote_con_raza(http_client, esc, esc["raza_alt"])
    await _ejecutar(esc, "UPDATE breeds SET is_active = false WHERE id = :i",
                    i=esc["raza_alt"])

    r = await http_client.put(f"/api/v1/lots/{lote_id}", headers=_token(esc["u_a"]),
                              json={"breed_id": esc["raza_alt"]})
    assert r.status_code == 200, (r.status_code, r.text[:300])
    assert await _breed_id_en_bd(esc, lote_id) == esc["raza_alt"], (
        "la edición alteró la raza histórica")


async def test_c3_08_edicion_a_otra_raza_activa_es_200(http_client, esc):
    """(h) Control: cambiar a otra raza **activa** sigue siendo legítimo."""
    lote_id = await _lote_con_raza(http_client, esc, esc["raza_activa"])

    r = await http_client.put(f"/api/v1/lots/{lote_id}", headers=_token(esc["u_a"]),
                              json={"breed_id": esc["raza_alt"]})
    assert r.status_code == 200, (r.status_code, r.text[:300])
    assert await _breed_id_en_bd(esc, lote_id) == esc["raza_alt"]
