"""`SEC-04-01` · catálogos **globales** (`breeds`, `productive-phases`) escribibles por empresas.

`Breed` y `ProductivePhase` (`app/masters/models.py`) **no** declaran `company_id` y tampoco
están en `MasterService._INQUILINO_POR_PADRE`, de modo que el filtro de inquilino del CRUD
genérico (`register_crud`, rutas `/api/v1/masters/<entidad>`) no acota nada: cualquier rol de
empresa con `masters:create|update|delete` escribe el catálogo que comparten todas. El
hallazgo es de **escritura**, no de visibilidad: que ambas empresas vean la raza global es el
diseño.

```
CONTROL        el lector no escribe · la raza global se ve desde A y desde B ·
               las líneas genéticas y los catálogos de empresa sí están aislados ·
               el alta de empresa ignora el `company_id` que manda el cliente
EXPLOTACIÓN    renombrar, dar de baja, crear razas globales, editar/baja de fases
               y colgar una raza de la línea genética de otra empresa (DEC-14)
```

Escenario (prefijo `SEC5-`):

```
Empresa A   línea genética A · rol_a (masters read/create/update/delete)
Empresa B   línea genética B · proveedor B · rol_b (ídem)
GLOBAL      raza global (genetic_line_id NULL) · fase productiva global
LECTOR_A    rol solo de lectura sobre masters · empresa A
```
"""
from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.auth.security import create_access_token

pytestmark = pytest.mark.asyncio

PREFIJO = "SEC5-"

#: Los dos catálogos globales del hallazgo: entidad de ruta → (tabla, clave del escenario).
CATALOGOS_GLOBALES: dict[str, tuple[str, str]] = {
    "breeds": ("breeds", "raza_global"),
    "productive-phases": ("productive_phases", "fase_global"),
}
IDS_GLOBALES = list(CATALOGOS_GLOBALES)


def _token(user_id: int, company_id: int | None = None) -> dict:
    """Cabecera `Bearer`. `company_id` reclama un contexto de empresa; `R-48` decide si vale."""
    datos: dict = {"sub": str(user_id)}
    if company_id is not None:
        datos["company_id"] = company_id
    return {"Authorization": f"Bearer {create_access_token(data=datos)}"}


@pytest_asyncio.fixture
async def esc(test_database_url):
    """Dos empresas, tres actores y los catálogos globales sembrados.

    ```
    Empresa A   línea genética A · rol_a (masters read/create/update/delete)
    Empresa B   línea genética B · proveedor B · rol_b (ídem)
    GLOBAL      raza global (genetic_line_id NULL) · fase productiva global
    LECTOR_A    rol solo de lectura sobre masters · empresa A
    ```

    No hay unidades de negocio ni lotes: estos catálogos no cuelgan de ninguno.
    """
    from app.auth.models import Permission, PermissionAction, Role, User
    from app.auth.security import hash_password
    from app.masters.models import (Breed, Company, GeneticLine, ProductivePhase,
                                    Supplier)

    motor = create_async_engine(test_database_url)
    async with async_sessionmaker(motor, expire_on_commit=False)() as s:
        a = Company(name=f"{PREFIJO}A-{uuid.uuid4().hex[:6]}", is_active=True)
        b = Company(name=f"{PREFIJO}B-{uuid.uuid4().hex[:6]}", is_active=True)
        s.add_all([a, b])
        await s.flush()

        PA = PermissionAction
        permisos_escritura = [
            ("masters", PA.READ), ("masters", PA.CREATE),
            ("masters", PA.UPDATE), ("masters", PA.DELETE),
        ]
        rol_a = Role(name=f"{PREFIJO}RolA-{uuid.uuid4().hex[:6]}", company_id=a.id,
                     is_active=True)
        rol_b = Role(name=f"{PREFIJO}RolB-{uuid.uuid4().hex[:6]}", company_id=b.id,
                     is_active=True)
        rol_lector = Role(name=f"{PREFIJO}RolLect-{uuid.uuid4().hex[:6]}", company_id=a.id,
                          is_active=True)
        s.add_all([rol_a, rol_b, rol_lector])
        await s.flush()
        for rol in (rol_a, rol_b):
            for modulo, accion in permisos_escritura:
                s.add(Permission(role_id=rol.id, module=modulo, action=accion,
                                 scope_type="company"))
        s.add(Permission(role_id=rol_lector.id, module="masters", action=PA.READ,
                         scope_type="company"))
        await s.flush()

        def _usuario(company_id, marca, rol):
            return User(first_name=marca, last_name="Sec5",
                        email=f"{PREFIJO}{uuid.uuid4().hex[:8]}@globalavicola.com",
                        username=f"{PREFIJO}{marca}-{uuid.uuid4().hex[:6]}",
                        hashed_password=hash_password("x1234567"),
                        company_id=company_id, role_id=rol.id, is_active=True)

        actor_a = _usuario(a.id, "ACTORA", rol_a)
        actor_b = _usuario(b.id, "ACTORB", rol_b)
        lector_a = _usuario(a.id, "LECTORA", rol_lector)
        s.add_all([actor_a, actor_b, lector_a])
        await s.flush()

        hexa = uuid.uuid4().hex[:4]
        linea_a = GeneticLine(company_id=a.id, name=f"{PREFIJO}LINEA-A-{hexa}",
                              code=f"{PREFIJO}LA-{hexa}", is_active=True)
        linea_b = GeneticLine(company_id=b.id, name=f"{PREFIJO}LINEA-B-{hexa}",
                              code=f"{PREFIJO}LB-{hexa}", is_active=True)
        # Catálogo global: sin `company_id` y sin línea genética (fila de plataforma).
        raza_global = Breed(name=f"{PREFIJO}RAZA-{hexa}", genetic_line_id=None,
                            is_active=True)
        # `code` es `String(20)`: `SEC5-` + 4 hex = 9 caracteres.
        fase_global = ProductivePhase(name=f"{PREFIJO}FASE-{hexa}",
                                      code=f"{PREFIJO}{hexa}", is_active=True)
        prov_b = Supplier(company_id=b.id, name=f"{PREFIJO}PROV-B-{hexa}", is_active=True)
        s.add_all([linea_a, linea_b, raza_global, fase_global, prov_b])
        await s.flush()
        await s.commit()

        datos = {
            "url": test_database_url, "a": a.id, "b": b.id,
            "actor_a": actor_a.id, "actor_b": actor_b.id, "lector_a": lector_a.id,
            "linea_a": linea_a.id, "linea_b": linea_b.id,
            "nombre_linea_b": linea_b.name,
            "raza_global": raza_global.id, "nombre_raza_global": raza_global.name,
            "fase_global": fase_global.id, "nombre_fase_global": fase_global.name,
            "prov_b": prov_b.id, "nombre_prov_b": prov_b.name,
        }
    yield datos

    async with motor.begin() as c:
        p = {"p": f"{PREFIJO}%"}
        for sql in (
            "DELETE FROM audit_logs WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM audit_logs WHERE user_id IN "
            "(SELECT id FROM users WHERE username LIKE :p)",
            # `breeds` referencia `genetic_lines`: primero las razas, después las líneas.
            "DELETE FROM breeds WHERE name LIKE :p",
            "DELETE FROM productive_phases WHERE name LIKE :p",
            "DELETE FROM genetic_weight_curves WHERE genetic_line_id IN "
            "(SELECT id FROM genetic_lines WHERE name LIKE :p)",
            "DELETE FROM suppliers WHERE name LIKE :p",
            "DELETE FROM genetic_lines WHERE name LIKE :p",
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
    """Primer valor escalar de una consulta cruda contra la base de pruebas."""
    motor = create_async_engine(esc["url"])
    try:
        async with async_sessionmaker(motor)() as s:
            return (await s.execute(text(sql), params)).scalar()
    finally:
        await motor.dispose()


async def _cuenta(esc, sql: str, **params) -> int:
    return int(await _valor(esc, sql, **params) or 0)


def _cuerpo_nuevo(entidad: str) -> dict:
    """Cuerpo válido de alta para el catálogo global indicado."""
    hexa = uuid.uuid4().hex[:6]
    if entidad == "breeds":
        return {"name": f"{PREFIJO}X-{hexa}"}
    return {"name": f"{PREFIJO}F-{hexa}", "code": f"{PREFIJO}{hexa}"}


# ══════════════════════════════════════════════════════════════════════════════
#  CONTROL — debe pasar hoy, sin marca
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("entidad", IDS_GLOBALES)
async def test_lector_no_puede_escribir_catalogos_globales(http_client, esc, entidad):
    """Sin `masters:create|update|delete` no hay escritura, ni propia ni global.

    Fija que el 403 que piden los tests de explotación es la contención que falta, y no la
    ausencia de permiso del actor que lo intenta.
    """
    tabla, clave = CATALOGOS_GLOBALES[entidad]
    cabecera = _token(esc["lector_a"])
    id_sembrado = esc[clave]
    cuerpo = _cuerpo_nuevo(entidad)

    r = await http_client.post(f"/api/v1/masters/{entidad}", headers=cabecera, json=cuerpo)
    assert r.status_code == 403, ("alta", r.status_code, r.text[:200])

    r = await http_client.put(f"/api/v1/masters/{entidad}/{id_sembrado}", headers=cabecera,
                              json=cuerpo)
    assert r.status_code == 403, ("edición", r.status_code, r.text[:200])

    r = await http_client.delete(f"/api/v1/masters/{entidad}/{id_sembrado}", headers=cabecera)
    assert r.status_code == 403, ("baja", r.status_code, r.text[:200])

    assert await _cuenta(esc, f"SELECT count(*) FROM {tabla} WHERE id = :i AND is_active",
                         i=id_sembrado) == 1, "el lector alteró la fila sembrada"


async def test_ambas_empresas_ven_la_raza_global(http_client, esc):
    """La raza global la ven A y B. **Eso no es el defecto**: es el diseño del catálogo.

    El defecto de `SEC-04-01` es la escritura compartida, que cubren los tests marcados con
    `xfail`. Esta prueba documenta la mitad legítima del comportamiento para que un futuro
    endurecimiento no confunda «ocultarla» con «protegerla».
    """
    for actor in ("actor_a", "actor_b"):
        r = await http_client.get(
            "/api/v1/masters/breeds",
            params={"limit": 100, "search": esc["nombre_raza_global"]},
            headers=_token(esc[actor]))
        assert r.status_code == 200, (actor, r.status_code, r.text[:200])
        assert esc["raza_global"] in {i["id"] for i in r.json()}, (
            f"{actor} no ve la raza global: {r.text[:200]}")


async def test_lineas_geneticas_estan_aisladas(http_client, esc):
    """El vecino que **sí** está acotado: la línea genética declara `company_id`.

    La línea de B es inexistente para A en detalle, edición y baja, y no aparece ni en el
    listado ni en la búsqueda exacta.
    """
    cabecera = _token(esc["actor_a"])

    r = await http_client.get(f"/api/v1/masters/genetic-lines/{esc['linea_b']}",
                              headers=cabecera)
    assert r.status_code == 404, ("detalle de la línea de B", r.status_code, r.text[:200])

    # `GeneticLineUpdate` admite `name` suelto.
    r = await http_client.put(f"/api/v1/masters/genetic-lines/{esc['linea_b']}",
                              headers=cabecera, json={"name": "x"})
    assert r.status_code == 404, ("edición de la línea de B", r.status_code, r.text[:200])

    r = await http_client.delete(f"/api/v1/masters/genetic-lines/{esc['linea_b']}",
                                 headers=cabecera)
    assert r.status_code == 404, ("baja de la línea de B", r.status_code, r.text[:200])

    r = await http_client.get("/api/v1/masters/genetic-lines", params={"limit": 100},
                              headers=cabecera)
    assert r.status_code == 200, r.text
    assert esc["linea_b"] not in {i["id"] for i in r.json()}, (
        "fuga: el listado de A trae la línea genética de B")

    r = await http_client.get("/api/v1/masters/genetic-lines",
                              params={"search": esc["nombre_linea_b"]}, headers=cabecera)
    assert r.status_code == 200, r.text
    assert r.json() == [], f"la búsqueda de A devolvió la línea de B: {r.text[:200]}"
    assert r.headers.get("X-Total-Count") == "0", (
        f"el recuento delata la línea ajena: {r.headers.get('X-Total-Count')}")

    assert await _cuenta(
        esc, "SELECT count(*) FROM genetic_lines WHERE id = :i AND is_active AND name = :n",
        i=esc["linea_b"], n=esc["nombre_linea_b"]) == 1, "la línea de B quedó tocada"


async def test_catalogo_de_empresa_ajeno_da_404_en_escritura(http_client, esc):
    """Un proveedor de B —catálogo con `company_id`— no se edita ni se da de baja desde A."""
    cabecera = _token(esc["actor_a"])
    otro_nombre = f"{PREFIJO}PROV-EDITADO-{uuid.uuid4().hex[:4]}"

    r = await http_client.put(f"/api/v1/masters/suppliers/{esc['prov_b']}", headers=cabecera,
                              json={"name": otro_nombre})
    assert r.status_code == 404, ("edición del proveedor de B", r.status_code, r.text[:200])

    r = await http_client.delete(f"/api/v1/masters/suppliers/{esc['prov_b']}",
                                 headers=cabecera)
    assert r.status_code == 404, ("baja del proveedor de B", r.status_code, r.text[:200])

    assert await _cuenta(
        esc, "SELECT count(*) FROM suppliers WHERE id = :i AND is_active AND name = :n",
        i=esc["prov_b"], n=esc["nombre_prov_b"]) == 1, "el proveedor de B quedó tocado"


async def test_alta_de_catalogo_de_empresa_ignora_company_id_del_cliente(http_client, esc):
    """`R-196`/`R-50`: la empresa de la fila la resuelve el servidor, no el cuerpo.

    Se manda el `company_id` de B en el alta desde A. Lo que importa no es el código de
    respuesta —si el esquema llegara a rechazar el campo, tampoco habría fila— sino que
    ninguna fila quede con la empresa ajena.
    """
    nombre = f"{PREFIJO}PROV-AJENO-{uuid.uuid4().hex[:6]}"
    r = await http_client.post("/api/v1/masters/suppliers", headers=_token(esc["actor_a"]),
                               json={"name": nombre, "company_id": esc["b"]})

    assert await _cuenta(
        esc, "SELECT count(*) FROM suppliers WHERE name = :n AND company_id = :b",
        n=nombre, b=esc["b"]) == 0, "la fila quedó asignada a la empresa B"

    if r.status_code >= 400:
        assert r.status_code in (400, 403, 422), (r.status_code, r.text[:200])
        return

    assert r.status_code == 201, (r.status_code, r.text[:200])
    empresa = await _valor(esc, "SELECT company_id FROM suppliers WHERE name = :n", n=nombre)
    assert empresa == esc["a"], (
        f"la fila quedó en la empresa {empresa}; el actor es de la empresa {esc['a']}")


# ══════════════════════════════════════════════════════════════════════════════
#  EXPLOTACIÓN — hoy el defecto existe; se afirma el comportamiento seguro
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.xfail(strict=True,
                   reason="SEC-04-01: `breeds` es catálogo global y un rol de empresa lo edita")
async def test_empresa_no_puede_renombrar_raza_global(http_client, esc):
    """Renombrar la raza compartida cambia lo que ven todas las empresas."""
    nuevo = f"{PREFIJO}RENOMBRADA-{uuid.uuid4().hex[:6]}"

    r = await http_client.put(f"/api/v1/masters/breeds/{esc['raza_global']}",
                              headers=_token(esc["actor_a"]), json={"name": nuevo})
    assert r.status_code == 403, ("renombró la raza global", r.status_code, r.text[:200])

    r = await http_client.get("/api/v1/masters/breeds",
                              params={"limit": 100, "search": nuevo},
                              headers=_token(esc["actor_b"]))
    assert r.status_code == 200, r.text
    assert r.json() == [], "la empresa B ve el nombre nuevo de la raza global"


@pytest.mark.xfail(strict=True,
                   reason="SEC-04-01: `breeds` es catálogo global y un rol de empresa lo da de baja")
async def test_empresa_no_puede_dar_de_baja_raza_global(http_client, esc):
    """La baja es lógica (`is_active=False`), y deja sin raza a las demás empresas."""
    r = await http_client.delete(f"/api/v1/masters/breeds/{esc['raza_global']}",
                                 headers=_token(esc["actor_a"]))
    assert r.status_code == 403, ("dio de baja la raza global", r.status_code, r.text[:200])
    assert await _cuenta(esc, "SELECT count(*) FROM breeds WHERE id = :i AND is_active",
                         i=esc["raza_global"]) == 1, "la raza global quedó dada de baja"


@pytest.mark.xfail(strict=True,
                   reason="SEC-04-01: `breeds` no restringe el alta a la autoridad global")
async def test_empresa_no_puede_crear_raza_global(http_client, esc):
    """Una raza creada desde A no lleva `company_id` que la acote: la ven todas."""
    nombre = f"{PREFIJO}GLOBAL-AJENA-{uuid.uuid4().hex[:6]}"

    r = await http_client.post("/api/v1/masters/breeds", headers=_token(esc["actor_a"]),
                               json={"name": nombre})
    assert r.status_code == 403, ("la empresa creó una raza global", r.status_code,
                                  r.text[:200])

    r = await http_client.get("/api/v1/masters/breeds",
                              params={"limit": 100, "search": nombre},
                              headers=_token(esc["actor_b"]))
    assert r.status_code == 200, r.text
    assert r.json() == [], "la raza creada por A quedó visible para la empresa B"


@pytest.mark.parametrize("metodo", ["put", "delete"])
@pytest.mark.xfail(strict=True,
                   reason="SEC-04-01: `productive-phases` es catálogo global y un rol de "
                          "empresa lo edita y lo da de baja")
async def test_empresa_no_puede_editar_ni_dar_de_baja_fase_productiva(http_client, esc, metodo):
    """Las fases productivas son el otro catálogo sin `company_id` del CRUD genérico."""
    cabecera = _token(esc["actor_a"])
    url = f"/api/v1/masters/productive-phases/{esc['fase_global']}"
    if metodo == "put":
        r = await http_client.put(
            url, headers=cabecera,
            json={"name": f"{PREFIJO}RENOMBRADA-FASE-{uuid.uuid4().hex[:4]}"})
    else:
        r = await http_client.delete(url, headers=cabecera)
    assert r.status_code == 403, (metodo, "sobre la fase global", r.status_code, r.text[:200])


@pytest.mark.xfail(strict=True,
                   reason="SEC-04-01: `MasterService._PADRES_TENANT` no incluye "
                          "`genetic_line_id`")
async def test_raza_no_puede_apuntar_a_la_linea_genetica_de_otra_empresa(http_client, esc):
    """`DEC-14` está pendiente, pero esta pertenencia no depende de ella.

    Colgar una raza de la línea genética de otra empresa es la misma escritura entre
    inquilinos que `R-59` prohíbe para granja y planta: `_verificar_padres` solo mira
    `farm_id` y `hatchery_id`.
    """
    nombre = f"{PREFIJO}RAZA-LINEA-B-{uuid.uuid4().hex[:6]}"

    r = await http_client.post("/api/v1/masters/breeds", headers=_token(esc["actor_a"]),
                               json={"name": nombre, "genetic_line_id": esc["linea_b"]})
    assert r.status_code in (400, 403, 404, 422), (
        "se creó una raza apuntando a la línea genética de la empresa B",
        r.status_code, r.text[:200])

