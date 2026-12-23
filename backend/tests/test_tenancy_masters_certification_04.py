"""`GA-UAT-BREEDER` · certificación 04 · aislamiento de inquilino en los maestros **derivados**.

Los diez tests que ya existen (`test_uat_breeder_hatchery_s2_masters_tenancy.py`,
`test_uat_breeder_hatchery_s2_houses_tenancy.py`) fijan la regla: `incubators` y `hatchers`
son de la empresa de su **planta** (`hatchery_id` → `Hatchery.company_id`) y `houses` de la
de su **granja** (`farm_id` → `Farm.company_id`), porque ninguno de los tres declara
`company_id` propio. Este archivo cubre los **huecos** de esa certificación, que no son la
regla sino sus bordes:

```
SIMETRÍA        B también está aislado de A (los diez tests existentes solo miran desde A)
BÚSQUEDA        `?search=` no es una puerta lateral al dato ajeno
PAGINACIÓN      el recuento no delata filas ajenas (`§36`) y la página tampoco
SUPERADMIN      sin contexto → cero filas; situado → solo la empresa elegida (`OD-14`)
R-48            el claim `company_id` de un usuario normal no mueve su empresa
ESCRITURA       crear bajo un padre ajeno no deja fila (`R-59`)
OPERACIÓN       una operación de incubadora con máquina/galpón ajenos da `BR-07`
CONTROL         lo propio sí funciona, para que el rojo de arriba diga algo
```

Escenario (prefijo `CERT4-`):

```
Empresa A   planta A + incubadora A + nacedora A · granja A + galpón A · lote de incubadora
Empresa B   planta B + incubadora B + nacedora B · granja B + galpón B
ACTOR_A     masters read/create/update/delete · operations create/read · empresa A
ACTOR_B     ídem · empresa B
SUPER       comodín (module="*", scope="all") en un rol de sistema · company_id NULL
```
"""
from __future__ import annotations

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
from tests.time_reference import lot_start_date, recent_event_date

pytestmark = pytest.mark.asyncio

PREFIJO = "CERT4-"

#: Cada recurso derivado y dónde vive su fila en el escenario.
#:
#:     recurso → (id de A · id de B · nombre de A · nombre de B · padre · campo del padre)
#:
#: `padre` es la clave del escenario sin sufijo de empresa (`planta` / `granja`), de modo que
#: el padre de la empresa `x` es `esc[f"{padre}_{x}"]`. Se declara una vez y no se deduce por
#: recurso en cada test: si mañana entra otro maestro colgado de un padre, entra por aquí.
RECURSOS: dict[str, tuple[str, str, str, str, str, str]] = {
    "incubators": ("inc_a", "inc_b", "nombre_inc_a", "nombre_inc_b", "planta", "hatchery_id"),
    "hatchers": ("nac_a", "nac_b", "nombre_nac_a", "nombre_nac_b", "planta", "hatchery_id"),
    "houses": ("galpon_a", "galpon_b", "nombre_galpon_a", "nombre_galpon_b", "granja", "farm_id"),
}
IDS_RECURSOS = list(RECURSOS)


def _token(user_id: int, company_id: int | None = None) -> dict:
    """Cabecera `Bearer`. `company_id` reclama un contexto de empresa; `R-48` decide si vale."""
    datos: dict = {"sub": str(user_id)}
    if company_id is not None:
        datos["company_id"] = company_id
    return {"Authorization": f"Bearer {create_access_token(data=datos)}"}


@pytest_asyncio.fixture
async def esc(test_database_url):
    """Dos empresas con planta, máquinas, granja y galpón propios, y tres actores.

    ```
    Empresa A   planta A · incubadora A · nacedora A · granja A · galpón A · lote de incubadora
    Empresa B   planta B · incubadora B · nacedora B · granja B · galpón B
    ACTOR_A     masters read/create/update/delete · operations create/read · empresa A
    ACTOR_B     ídem · empresa B
    SUPER       comodín ("*", "all") en rol de sistema (`company_id IS NULL`) · sin empresa
    ```

    Las unidades `breeder` y `hatchery` se habilitan en ambas empresas y se conceden a los dos
    actores: la operación de incubadora las exige antes de mirar ninguna referencia
    (`R-160`, `exigir_unidad_operativa`), y sin ellas el rojo de las pruebas de operación
    hablaría de la unidad y no del inquilino.
    """
    from app.auth.models import Permission, PermissionAction, Role, User
    from app.auth.security import hash_password
    from app.business_units.models import BusinessUnit, CompanyBusinessUnit
    from app.business_units.service import conceder_unidad
    from app.masters.models import (BirdTypeEnum, Company, Farm, FarmType, Hatcher, Hatchery,
                                    House, Incubator, Lot, LotStatus)

    motor = create_async_engine(test_database_url)
    async with async_sessionmaker(motor, expire_on_commit=False)() as s:
        a = Company(name=f"{PREFIJO}A-{uuid.uuid4().hex[:6]}", is_active=True)
        b = Company(name=f"{PREFIJO}B-{uuid.uuid4().hex[:6]}", is_active=True)
        s.add_all([a, b])
        await s.flush()

        unidades = {u.code: u for u in (await s.execute(select(BusinessUnit))).scalars()}
        habilitaciones = {}
        for empresa in (a, b):
            for code in ("breeder", "hatchery"):
                fila = CompanyBusinessUnit(company_id=empresa.id,
                                           business_unit_id=unidades[code].id, is_enabled=True)
                s.add(fila)
                await s.flush()
                habilitaciones[(empresa.id, code)] = fila

        PA = PermissionAction
        permisos = [
            ("masters", PA.READ), ("masters", PA.CREATE),
            ("masters", PA.UPDATE), ("masters", PA.DELETE),
            ("operations", PA.CREATE), ("operations", PA.READ), ("lots", PA.READ),
        ]
        rol_a = Role(name=f"{PREFIJO}RolA-{uuid.uuid4().hex[:6]}", company_id=a.id, is_active=True)
        rol_b = Role(name=f"{PREFIJO}RolB-{uuid.uuid4().hex[:6]}", company_id=b.id, is_active=True)
        # `R-199` · `OD-13.c`: la autoridad global exige el comodín en un rol **de sistema**
        # (`company_id IS NULL`); en un rol de inquilino el comodín no confiere nada.
        rol_global = Role(name=f"{PREFIJO}Global-{uuid.uuid4().hex[:6]}", company_id=None,
                          is_active=True)
        s.add_all([rol_a, rol_b, rol_global])
        await s.flush()
        for rol in (rol_a, rol_b):
            for modulo, accion in permisos:
                s.add(Permission(role_id=rol.id, module=modulo, action=accion,
                                 scope_type="company"))
        for accion in PA:
            s.add(Permission(role_id=rol_global.id, module="*", action=accion, scope_type="all"))
        await s.flush()

        def _usuario(company_id, marca, rol):
            return User(first_name=marca, last_name="Cert4",
                        email=f"{PREFIJO}{uuid.uuid4().hex[:8]}@globalavicola.com",
                        username=f"{PREFIJO}{marca}-{uuid.uuid4().hex[:6]}",
                        hashed_password=hash_password("x1234567"),
                        company_id=company_id, role_id=rol.id, is_active=True)

        actor_a = _usuario(a.id, "ACTORA", rol_a)
        actor_b = _usuario(b.id, "ACTORB", rol_b)
        super_admin = _usuario(None, "SUPER", rol_global)
        s.add_all([actor_a, actor_b, super_admin])
        await s.flush()
        for code in ("breeder", "hatchery"):
            await conceder_unidad(s, user=actor_a,
                                  company_business_unit=habilitaciones[(a.id, code)])
            await conceder_unidad(s, user=actor_b,
                                  company_business_unit=habilitaciones[(b.id, code)])

        hexa = uuid.uuid4().hex[:4]
        planta_a = Hatchery(company_id=a.id, name=f"{PREFIJO}PLANTA-A-{hexa}",
                            code=f"{PREFIJO}PA-{hexa}", is_active=True)
        planta_b = Hatchery(company_id=b.id, name=f"{PREFIJO}PLANTA-B-{hexa}",
                            code=f"{PREFIJO}PB-{hexa}", is_active=True)
        granja_a = Farm(company_id=a.id, name=f"{PREFIJO}GRANJA-A-{hexa}",
                        code=f"{PREFIJO}GA-{hexa}", farm_type=FarmType.BREEDING, is_active=True)
        granja_b = Farm(company_id=b.id, name=f"{PREFIJO}GRANJA-B-{hexa}",
                        code=f"{PREFIJO}GB-{hexa}", farm_type=FarmType.BREEDING, is_active=True)
        s.add_all([planta_a, planta_b, granja_a, granja_b])
        await s.flush()

        inc_a = Incubator(hatchery_id=planta_a.id, name=f"{PREFIJO}INC-A-{hexa}", is_active=True)
        inc_b = Incubator(hatchery_id=planta_b.id, name=f"{PREFIJO}INC-B-{hexa}", is_active=True)
        nac_a = Hatcher(hatchery_id=planta_a.id, name=f"{PREFIJO}NAC-A-{hexa}", is_active=True)
        nac_b = Hatcher(hatchery_id=planta_b.id, name=f"{PREFIJO}NAC-B-{hexa}", is_active=True)
        galpon_a = House(farm_id=granja_a.id, name=f"{PREFIJO}GALP-A-{hexa}", is_active=True)
        galpon_b = House(farm_id=granja_b.id, name=f"{PREFIJO}GALP-B-{hexa}", is_active=True)
        s.add_all([inc_a, inc_b, nac_a, nac_b, galpon_a, galpon_b])
        await s.flush()

        lote_a = Lot(company_id=a.id, lot_code=f"{PREFIJO}LOTE-A-{hexa}",
                     bird_type=BirdTypeEnum.HATCHERY, status=LotStatus.ACTIVE,
                     farm_id=granja_a.id, house_id=galpon_a.id, start_date=lot_start_date())
        s.add(lote_a)
        await s.flush()
        await s.commit()

        datos = {
            "url": test_database_url, "a": a.id, "b": b.id,
            "actor_a": actor_a.id, "actor_b": actor_b.id, "super_admin": super_admin.id,
            "planta_a": planta_a.id, "planta_b": planta_b.id,
            "granja_a": granja_a.id, "granja_b": granja_b.id,
            "inc_a": inc_a.id, "inc_b": inc_b.id,
            "nac_a": nac_a.id, "nac_b": nac_b.id,
            "galpon_a": galpon_a.id, "galpon_b": galpon_b.id,
            "nombre_inc_a": inc_a.name, "nombre_inc_b": inc_b.name,
            "nombre_nac_a": nac_a.name, "nombre_nac_b": nac_b.name,
            "nombre_galpon_a": galpon_a.name, "nombre_galpon_b": galpon_b.name,
            "lote_a": lote_a.id,
        }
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
            "DELETE FROM approval_actions WHERE event_id IN (SELECT id FROM operational_events "
            "WHERE company_id IN (SELECT id FROM companies WHERE name LIKE :p))",
            "DELETE FROM correction_logs WHERE event_id IN (SELECT id FROM operational_events "
            "WHERE company_id IN (SELECT id FROM companies WHERE name LIKE :p))",
            "DELETE FROM operational_alerts WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM hatchery_params WHERE event_id IN (SELECT id FROM operational_events "
            "WHERE company_id IN (SELECT id FROM companies WHERE name LIKE :p))",
            "DELETE FROM feed_movements WHERE event_id IN (SELECT id FROM operational_events "
            "WHERE company_id IN (SELECT id FROM companies WHERE name LIKE :p))",
            "DELETE FROM bird_movements WHERE event_id IN (SELECT id FROM operational_events "
            "WHERE company_id IN (SELECT id FROM companies WHERE name LIKE :p))",
            "DELETE FROM egg_movements WHERE event_id IN (SELECT id FROM operational_events "
            "WHERE company_id IN (SELECT id FROM companies WHERE name LIKE :p))",
            "DELETE FROM inspection_details WHERE event_id IN (SELECT id FROM operational_events "
            "WHERE company_id IN (SELECT id FROM companies WHERE name LIKE :p))",
            "DELETE FROM operational_events WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM lot_phases WHERE lot_id IN (SELECT id FROM lots WHERE lot_code LIKE :p)",
            "DELETE FROM lots WHERE lot_code LIKE :p",
            "DELETE FROM incubators WHERE name LIKE :p",
            "DELETE FROM hatchers WHERE name LIKE :p",
            "DELETE FROM hatcheries WHERE name LIKE :p",
            "DELETE FROM houses WHERE name LIKE :p",
            "DELETE FROM farms WHERE name LIKE :p",
            "DELETE FROM company_business_units WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p)",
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

async def _cuenta(esc, sql: str, **params) -> int:
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor)() as s:
            return int((await s.execute(text(sql), params)).scalar() or 0)
    finally:
        await motor.dispose()


async def _sembrar(esc, recurso: str, empresa: str, n: int, marca: str) -> list[int]:
    """Inserta `n` filas más del recurso bajo el padre de la empresa indicada.

    Se crean **después** de las del escenario, de modo que tengan identificador más alto: es
    lo que hace que un filtro aplicado después de paginar deje fuera lo propio, y la prueba
    lo note.
    """
    from app.masters import models as m

    _, _, _, _, padre, campo = RECURSOS[recurso]
    modelo = {"incubators": m.Incubator, "hatchers": m.Hatcher, "houses": m.House}[recurso]
    ids: list[int] = []
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor, expire_on_commit=False)() as s:
            for i in range(n):
                fila = modelo(**{
                    campo: esc[f"{padre}_{empresa}"],
                    "name": f"{PREFIJO}{marca}-{i}-{uuid.uuid4().hex[:4]}",
                    "is_active": True,
                })
                s.add(fila)
                await s.flush()
                ids.append(fila.id)
            await s.commit()
    finally:
        await motor.dispose()
    return ids


async def _eventos_de_a(esc) -> int:
    return await _cuenta(esc, "SELECT count(*) FROM operational_events WHERE company_id = :a",
                         a=esc["a"])


def _es_br(r, regla: str) -> bool:
    return r.status_code == 400 and r.json().get("rule") == regla


def _cuerpo_incubadora(esc, **extra) -> dict:
    """Cuerpo mínimo de una operación de incubadora (`test_master_reference_tenancy.py`)."""
    cuerpo = {
        "lot_id": esc["lote_a"], "event_type": "incubation_load",
        "event_date": recent_event_date(),
        "farm_id": esc["granja_a"], "house_id": esc["galpon_a"],
    }
    cuerpo.update(extra)
    return cuerpo


# ══════════════════════════════════════════════════════════════════════════════
#  1 · Simetría — los dos lados del aislamiento
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("recurso", IDS_RECURSOS)
async def test_cert04_listado_de_cada_empresa_solo_trae_lo_suyo(http_client, esc, recurso):
    """Los diez tests existentes miran desde A. Aquí miran los dos, y en ambos sentidos.

    Sin esto, un filtro que negara a todo el mundo —o que acotara solo en una dirección—
    pasaría la mitad de las comprobaciones sin que nadie lo notara.
    """
    id_a, id_b, nombre_a, nombre_b, _padre, _campo = RECURSOS[recurso]

    r = await http_client.get(f"/api/v1/masters/{recurso}?limit=100",
                              headers=_token(esc["actor_a"]))
    assert r.status_code == 200, ("listado de A", r.status_code, r.text[:200])
    ids, nombres = {i["id"] for i in r.json()}, {i["name"] for i in r.json()}
    assert esc[id_a] in ids, "el actor de A debe ver su propia fila"
    assert esc[nombre_a] in nombres, "el actor de A debe ver su propia fila"
    assert esc[id_b] not in ids, "fuga: el actor de A recibió la fila de la empresa B"
    assert esc[nombre_b] not in r.text, "fuga: viajó el nombre de la fila de la empresa B"

    r = await http_client.get(f"/api/v1/masters/{recurso}?limit=100",
                              headers=_token(esc["actor_b"]))
    assert r.status_code == 200, ("listado de B", r.status_code, r.text[:200])
    ids, nombres = {i["id"] for i in r.json()}, {i["name"] for i in r.json()}
    assert esc[id_b] in ids, "el actor de B debe ver su propia fila"
    assert esc[nombre_b] in nombres
    assert esc[id_a] not in ids, "fuga: el actor de B recibió la fila de la empresa A"
    assert esc[nombre_a] not in r.text, "fuga: viajó el nombre de la fila de la empresa A"


# ══════════════════════════════════════════════════════════════════════════════
#  2 · Búsqueda — `?search=` no abre una puerta lateral
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("recurso", IDS_RECURSOS)
async def test_cert04_la_busqueda_no_encuentra_la_fila_ajena(http_client, esc, recurso):
    """Conocer el nombre exacto de la fila ajena no la trae.

    `MasterService.get_all` acota antes de aplicar el texto buscado; si se invirtiera el
    orden, la búsqueda exacta devolvería la fila de la otra empresa.
    """
    _id_a, _id_b, nombre_a, nombre_b, _padre, _campo = RECURSOS[recurso]

    r = await http_client.get(f"/api/v1/masters/{recurso}", params={"search": nombre_b},
                              headers=_token(esc["actor_a"]))
    assert r.status_code == 200, r.text
    assert r.json() == [], f"la búsqueda de A devolvió filas de B: {r.text[:200]}"
    assert nombre_b not in r.text, "viajó el nombre de la fila de la empresa B"
    assert r.headers.get("X-Total-Count") == "0", (
        f"el recuento delata la fila ajena: {r.headers.get('X-Total-Count')}")

    r = await http_client.get(f"/api/v1/masters/{recurso}", params={"search": nombre_a},
                              headers=_token(esc["actor_b"]))
    assert r.status_code == 200, r.text
    assert r.json() == [], f"la búsqueda de B devolvió filas de A: {r.text[:200]}"
    assert nombre_a not in r.text, "viajó el nombre de la fila de la empresa A"
    assert r.headers.get("X-Total-Count") == "0"


# ══════════════════════════════════════════════════════════════════════════════
#  3 · Paginación — treinta filas ajenas no desplazan ni se cuentan
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("recurso", IDS_RECURSOS)
async def test_cert04_el_total_y_las_paginas_ignoran_las_filas_ajenas(http_client, esc, recurso):
    """Treinta filas en B y dos en A; las dos de A son las **más recientes**.

    ```
    FILTRO EN LA CONSULTA   A tiene 2 · total == 2 · ninguna página trae filas de B
    FILTRO DESPUÉS          el total diría 32 y las filas propias quedarían fuera de página
    ```

    El total viaja en `X-Total-Count`, la misma forma que comprueba el test de paginación de
    granjas (`test_master_tenant_isolation.py`).
    """
    id_a, id_b, _nombre_a, _nombre_b, _padre, _campo = RECURSOS[recurso]
    ajenas = await _sembrar(esc, recurso, "b", 29, "PAGINA-B")  # 29 + la del escenario = 30
    await _sembrar(esc, recurso, "a", 1, "PAGINA-A")  # 1 + la del escenario = 2
    assert len(ajenas) == 29

    r = await http_client.get(f"/api/v1/masters/{recurso}?limit=10",
                              headers=_token(esc["actor_a"]))
    assert r.status_code == 200, r.text
    total = r.headers.get("X-Total-Count")
    assert total is not None, "el listado debe declarar X-Total-Count"
    assert int(total) == 2, f"el recuento delata filas ajenas: {total}"

    # Ninguna página de A trae una fila de B, y las dos propias están.
    propias, skip = [], 0
    while True:
        p = await http_client.get(f"/api/v1/masters/{recurso}?skip={skip}&limit=10",
                                  headers=_token(esc["actor_a"]))
        assert p.status_code == 200, p.text
        pagina = p.json()
        propias += [i["id"] for i in pagina]
        assert not ({i["id"] for i in pagina} & set(ajenas)), (
            f"página con skip={skip}: aparecieron filas de la empresa B")
        if len(pagina) < 10:
            break
        skip += 10
    assert esc[id_a] in propias, "la fila propia no aparece en ninguna página de A"
    assert esc[id_b] not in propias and len(propias) == 2, f"páginas de A: {propias}"

    # Y el otro lado: B ve las suyas treinta y ninguna de A.
    r = await http_client.get(f"/api/v1/masters/{recurso}?limit=10",
                              headers=_token(esc["actor_b"]))
    assert r.status_code == 200, r.text
    assert int(r.headers.get("X-Total-Count", "0")) == 30, (
        f"total de B: {r.headers.get('X-Total-Count')}")
    vistas, skip = [], 0
    while True:
        p = await http_client.get(f"/api/v1/masters/{recurso}?skip={skip}&limit=10",
                                  headers=_token(esc["actor_b"]))
        assert p.status_code == 200, p.text
        pagina = p.json()
        vistas += [i["id"] for i in pagina]
        assert esc[id_a] not in {i["id"] for i in pagina}, "B recibió la fila de A"
        if len(pagina) < 10:
            break
        skip += 10
    assert len(vistas) == 30, f"B debía recibir 30 filas en total: {len(vistas)}"
    assert set(ajenas) <= set(vistas)


# ══════════════════════════════════════════════════════════════════════════════
#  4 · Detalle directo por identificador — 404 en los dos sentidos
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("recurso", IDS_RECURSOS)
async def test_cert04_detalle_de_la_fila_ajena_da_404_en_ambos_sentidos(http_client, esc, recurso):
    """Conocer el identificador no abre la fila, ni de A hacia B ni de B hacia A."""
    id_a, id_b, _nombre_a, _nombre_b, _padre, _campo = RECURSOS[recurso]

    r = await http_client.get(f"/api/v1/masters/{recurso}/{esc[id_b]}",
                              headers=_token(esc["actor_a"]))
    assert r.status_code == 404, ("A sobre el id de B", r.status_code, r.text[:200])

    r = await http_client.get(f"/api/v1/masters/{recurso}/{esc[id_a]}",
                              headers=_token(esc["actor_b"]))
    assert r.status_code == 404, ("B sobre el id de A", r.status_code, r.text[:200])


# ══════════════════════════════════════════════════════════════════════════════
#  5 · Super Administrador — sin contexto cero filas; situado, solo la elegida
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("recurso", IDS_RECURSOS)
async def test_cert04_superadmin_sin_contexto_ve_cero_filas(http_client, esc, recurso):
    """`OD-14.d`. Estas superficies son de inquilino, no de control global: sin empresa
    elegida no hay unión de empresas, hay cero filas."""
    _id_a, _id_b, nombre_a, nombre_b, _padre, _campo = RECURSOS[recurso]
    r = await http_client.get(f"/api/v1/masters/{recurso}?limit=100",
                              headers=_token(esc["super_admin"]))
    assert r.status_code == 200, r.text
    assert r.json() == [], f"la autoridad global sin contexto recibió filas: {r.text[:200]}"
    assert nombre_a not in r.text and nombre_b not in r.text


@pytest.mark.parametrize("recurso", IDS_RECURSOS)
async def test_cert04_superadmin_situado_en_a_ve_solo_a(http_client, esc, recurso):
    """`OD-14.b`: la autoridad global se sitúa con `POST /switch-company` y opera en una sola
    empresa. Sitúa en A y no puede ver B."""
    id_a, id_b, _nombre_a, nombre_b, _padre, _campo = RECURSOS[recurso]
    cambio = await http_client.post("/api/v1/switch-company",
                                    headers=_token(esc["super_admin"]),
                                    json={"company_id": esc["a"]})
    assert cambio.status_code == 200, ("switch-company a A", cambio.status_code, cambio.text[:200])
    cabecera = {"Authorization": f"Bearer {cambio.json()['access_token']}"}

    r = await http_client.get(f"/api/v1/masters/{recurso}?limit=100", headers=cabecera)
    assert r.status_code == 200, r.text
    ids = {i["id"] for i in r.json()}
    assert esc[id_a] in ids, "situado en A debe ver la fila de A"
    assert esc[id_b] not in ids, "fuga: situado en A recibió la fila de la empresa B"
    assert nombre_b not in r.text


@pytest.mark.parametrize("recurso", IDS_RECURSOS)
async def test_cert04_superadmin_situado_en_b_ve_solo_b(http_client, esc, recurso):
    """El otro lado del contexto: el mismo actor, situado en B, no ve A."""
    id_a, id_b, nombre_a, _nombre_b, _padre, _campo = RECURSOS[recurso]
    r = await http_client.get(f"/api/v1/masters/{recurso}?limit=100",
                              headers=_token(esc["super_admin"], company_id=esc["b"]))
    assert r.status_code == 200, r.text
    ids = {i["id"] for i in r.json()}
    assert esc[id_b] in ids, "situado en B debe ver la fila de B"
    assert esc[id_a] not in ids, "fuga: situado en B recibió la fila de la empresa A"
    assert nombre_a not in r.text


# ══════════════════════════════════════════════════════════════════════════════
#  6 · `R-48` — el claim de empresa de un usuario normal se ignora
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("recurso", IDS_RECURSOS)
async def test_cert04_usuario_normal_no_cambia_de_empresa_con_el_claim(http_client, esc, recurso):
    """Un usuario normal de A con un token que reclama la empresa B sigue en A.

    Si la reclamación valiera, el aislamiento entero se sostendría sobre una cadena que el
    cliente puede escribir: bastaría con pedir otra empresa para leerla.
    """
    id_a, id_b, _nombre_a, nombre_b, _padre, _campo = RECURSOS[recurso]
    r = await http_client.get(f"/api/v1/masters/{recurso}?limit=100",
                              headers=_token(esc["actor_a"], company_id=esc["b"]))
    assert r.status_code == 200, r.text
    ids = {i["id"] for i in r.json()}
    assert esc[id_a] in ids, "el claim no puede sacar al usuario de su empresa"
    assert esc[id_b] not in ids, "fuga: el claim de B movió de empresa al usuario de A"
    assert nombre_b not in r.text

    r = await http_client.get(f"/api/v1/masters/{recurso}/{esc[id_b]}",
                              headers=_token(esc["actor_a"], company_id=esc["b"]))
    assert r.status_code == 404, ("detalle con claim de B", r.status_code, r.text[:200])


# ══════════════════════════════════════════════════════════════════════════════
#  7 · Escritura — crear el hijo bajo un padre ajeno (`R-59`)
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("recurso", IDS_RECURSOS)
async def test_cert04_post_bajo_padre_ajeno_se_rechaza_y_no_deja_fila(http_client, esc, recurso):
    """La pertenencia no es solo del listado: el padre de otra empresa se rechaza, y sin
    rastro. La fila se busca en SQL crudo, no con la API —que tampoco la vería."""
    _id_a, _id_b, _nombre_a, _nombre_b, padre, campo = RECURSOS[recurso]
    antes = await _cuenta(esc, f"SELECT count(*) FROM {recurso}")
    nombre = f"{PREFIJO}BAJO-PADRE-AJENO-{uuid.uuid4().hex[:4]}"

    r = await http_client.post(f"/api/v1/masters/{recurso}", headers=_token(esc["actor_a"]),
                               json={"name": nombre, campo: esc[f"{padre}_b"]})
    assert r.status_code >= 400, (
        f"se creó un {recurso} bajo el padre de otra empresa: {r.status_code} {r.text[:200]}")

    despues = await _cuenta(esc, f"SELECT count(*) FROM {recurso}")
    assert despues == antes, f"se creó una fila pese al rechazo ({antes} → {despues})"
    assert await _cuenta(esc, f"SELECT count(*) FROM {recurso} WHERE name = :n", n=nombre) == 0


# ══════════════════════════════════════════════════════════════════════════════
#  8 · Operación de incubadora con referencias ajenas — `BR-07`
# ══════════════════════════════════════════════════════════════════════════════

async def test_cert04_operacion_con_nacedora_de_otra_empresa_da_br07(http_client, esc):
    """`BR-07` es el mismo código que ya se usa para `incubator_id` ajeno.

    La nacedora no declara `company_id`: pertenece a la empresa de su planta, y la de la
    otra empresa se comporta como inexistente. Sin fila: no basta el código HTTP.
    """
    antes = await _eventos_de_a(esc)
    r = await http_client.post(
        "/api/v1/operations", headers=_token(esc["actor_a"]),
        json=_cuerpo_incubadora(esc, hatchery_params=[
            {"quantity_loaded": 10, "hatcher_id": esc["nac_b"]}]))
    assert _es_br(r, "BR-07"), ("nacedora de la empresa B", r.status_code, r.text[:300])
    assert await _eventos_de_a(esc) == antes, "se archivó el evento con la nacedora ajena"


async def test_cert04_operacion_con_galpon_de_otra_empresa_da_br07(http_client, esc):
    """Ídem con la ubicación: el galpón del evento es de la empresa de su granja."""
    antes = await _eventos_de_a(esc)
    cuerpo = _cuerpo_incubadora(esc)
    cuerpo["house_id"] = esc["galpon_b"]
    r = await http_client.post("/api/v1/operations", headers=_token(esc["actor_a"]),
                               json=cuerpo)
    assert _es_br(r, "BR-07"), ("galpón de la empresa B", r.status_code, r.text[:300])
    assert await _eventos_de_a(esc) == antes, "se archivó el evento en el galpón de B"


# ══════════════════════════════════════════════════════════════════════════════
#  9 · Control positivo — lo propio sí opera (prueba del montaje)
# ══════════════════════════════════════════════════════════════════════════════

async def test_cert04_control_positivo_la_operacion_con_ids_propios_se_acepta(http_client, esc):
    """Si esto falla, el escenario está mal montado y el `BR-07` de arriba no dice nada.

    Se reproduce el montaje del test de referencia: primero la recepción de huevos, y luego
    la carga con planta y máquina propias.
    """
    base = {"lot_id": esc["lote_a"], "event_date": recent_event_date(),
            "farm_id": esc["granja_a"], "house_id": esc["galpon_a"]}
    r = await http_client.post(
        "/api/v1/operations", headers=_token(esc["actor_a"]),
        json={**base, "event_type": "egg_reception_hatchery",
              "egg_movements": [{"egg_type": "fertile", "quantity": 100}]})
    assert r.status_code == 201, ("recepción de huevos con ids propios", r.text[:300])

    r = await http_client.post(
        "/api/v1/operations", headers=_token(esc["actor_a"]),
        json={**_cuerpo_incubadora(esc), "hatchery_params": [
            {"quantity_loaded": 10, "hatchery_id": esc["planta_a"],
             "incubator_id": esc["inc_a"]}]})
    assert r.status_code == 201, ("incubadora propia", r.text[:300])

    r = await http_client.post(
        "/api/v1/operations", headers=_token(esc["actor_a"]),
        json={**_cuerpo_incubadora(esc), "hatchery_params": [
            # `DEC-04` (`RR-37`): la carga declara su incubadora; la nacedora propia sigue
            # declarada para que el control positivo mida su tenancy.
            {"quantity_loaded": 10, "hatchery_id": esc["planta_a"],
             "incubator_id": esc["inc_a"], "hatcher_id": esc["nac_a"]}]})
    assert r.status_code == 201, ("nacedora propia", r.text[:300])

