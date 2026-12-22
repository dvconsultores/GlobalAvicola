"""`SEC-04-01` · catálogos **globales** (`breeds`, `productive-phases`) reservados a la autoridad global.

`Breed` y `ProductivePhase` (`app/masters/models.py`) **no** declaran `company_id`: son catálogos
de plataforma que comparten todas las empresas, y que las dos empresas vean la raza global es el
diseño, no el defecto. `SEC-04-01` era un hallazgo de **escritura**: el CRUD genérico
(`register_crud`, rutas `/api/v1/masters/<entidad>`) dejaba que cualquier rol de inquilino con
`masters:create|update|delete` creara, renombrara y diera de baja el catálogo compartido, y que
colgara una raza de la línea genética de **otra** empresa (`MasterService._PADRES_TENANT` solo
miraba `farm_id` y `hatchery_id`).

Contención aplicada en `MasterService` (`app/masters/service.py`):

```
C-1  `_CATALOGOS_SOLO_AUTORIDAD_GLOBAL`   el alta, la edición y la baja de `breeds` y
                                          `productive_phases` exigen `is_super_admin` → `403`
                                          al inquilino, comprobado antes de resolver la fila.
                                          La lectura no cambia: el catálogo global se sigue
                                          listando y abriendo desde cualquier empresa.
C-2  `_MODELOS_CON_LINEA_GENETICA`        la `genetic_line_id` de una raza se valida con
                                          `verificar_catalogo_de_empresa` (`R-179`): la línea
                                          de plataforma y la propia se admiten, la ajena se
                                          comporta como inexistente (`BR-07`, `400`).
```

```
CONTROL        el lector no escribe · la raza global se ve desde A y desde B ·
               las líneas genéticas y los catálogos de empresa sí están aislados ·
               el alta de empresa ignora el `company_id` que manda el cliente ·
               la autoridad global administra el catálogo global (también sin empresa
               seleccionada) y la empresa A sigue leyéndolo · una raza con la línea
               genética de la empresa del actor se acepta
CONTENCIÓN     crear, renombrar y dar de baja razas y fases productivas globales desde una
               empresa → `403` · el mismo `403` sobre un id inexistente del catálogo global
               (la autoridad se exige antes de resolver la fila: el inquilino no sondea
               qué identificadores existen) · colgar una raza de la línea genética de otra
               empresa → `BR-07`
```

Escenario (prefijo `SEC5-`):

```
Empresa A     línea genética A · rol_a (masters read/create/update/delete)
Empresa B     línea genética B · proveedor B · rol_b (ídem)
GLOBAL        raza global (genetic_line_id NULL) · fase productiva global · línea de plataforma
LECTOR_A      rol solo de lectura sobre masters · empresa A
SUPER         autoridad global (`is_super_admin`, rol de sistema sin empresa)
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

#: Clave del escenario con el nombre de la fila global sembrada, por entidad de ruta.
NOMBRES_GLOBALES: dict[str, str] = {
    "breeds": "nombre_raza_global",
    "productive-phases": "nombre_fase_global",
}


def _token(user_id: int, company_id: int | None = None) -> dict:
    """Cabecera `Bearer`. `company_id` reclama un contexto de empresa; `R-48` decide si vale."""
    datos: dict = {"sub": str(user_id)}
    if company_id is not None:
        datos["company_id"] = company_id
    return {"Authorization": f"Bearer {create_access_token(data=datos)}"}


@pytest_asyncio.fixture
async def esc(test_database_url):
    """Dos empresas, cuatro actores y los catálogos globales sembrados.

    ```
    Empresa A     línea genética A · rol_a (masters read/create/update/delete)
    Empresa B     línea genética B · proveedor B · rol_b (ídem)
    GLOBAL        raza global (genetic_line_id NULL) · fase productiva global ·
                  línea genética de plataforma (`company_id NULL`)
    LECTOR_A      rol solo de lectura sobre masters · empresa A
    SUPER         autoridad global: rol de sistema (`company_id NULL`) con el comodín
                  `("*", …)` y alcance `all`, sin empresa asignada (`R-199`/`OD-13.c`)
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
        # Rol de **sistema** (`company_id NULL`): es lo que `R-199`/`OD-13.c` exige para que
        # el comodín sea autoridad global y no un permiso suelto de inquilino.
        rol_global = Role(name=f"{PREFIJO}RolGlobal-{uuid.uuid4().hex[:6]}", company_id=None,
                          is_active=True)
        s.add_all([rol_a, rol_b, rol_lector, rol_global])
        await s.flush()
        for rol in (rol_a, rol_b):
            for modulo, accion in permisos_escritura:
                s.add(Permission(role_id=rol.id, module=modulo, action=accion,
                                 scope_type="company"))
        s.add(Permission(role_id=rol_lector.id, module="masters", action=PA.READ,
                         scope_type="company"))
        for accion in PermissionAction:
            s.add(Permission(role_id=rol_global.id, module="*", action=accion,
                             scope_type="all"))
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
        # La autoridad global no pertenece a ninguna empresa: se sitúa con `switch-company`
        # o con el claim `company_id` del token (`OD-14.b`).
        superadmin = _usuario(None, "SUPER", rol_global)
        s.add_all([actor_a, actor_b, lector_a, superadmin])
        await s.flush()

        hexa = uuid.uuid4().hex[:4]
        linea_a = GeneticLine(company_id=a.id, name=f"{PREFIJO}LINEA-A-{hexa}",
                              code=f"{PREFIJO}LA-{hexa}", is_active=True)
        linea_b = GeneticLine(company_id=b.id, name=f"{PREFIJO}LINEA-B-{hexa}",
                              code=f"{PREFIJO}LB-{hexa}", is_active=True)
        # Línea de **plataforma**: `company_id NULL` = compartida por todas (`R-179`).
        linea_global = GeneticLine(company_id=None, name=f"{PREFIJO}LINEA-G-{hexa}",
                                   code=f"{PREFIJO}LG-{hexa}", is_active=True)
        # Catálogo global: sin `company_id` y sin línea genética (fila de plataforma).
        raza_global = Breed(name=f"{PREFIJO}RAZA-{hexa}", genetic_line_id=None,
                            is_active=True)
        # `code` es `String(20)`: `SEC5-` + 4 hex = 9 caracteres.
        fase_global = ProductivePhase(name=f"{PREFIJO}FASE-{hexa}",
                                      code=f"{PREFIJO}{hexa}", is_active=True)
        prov_b = Supplier(company_id=b.id, name=f"{PREFIJO}PROV-B-{hexa}", is_active=True)
        s.add_all([linea_a, linea_b, linea_global, raza_global, fase_global, prov_b])
        await s.flush()
        await s.commit()

        datos = {
            "url": test_database_url, "a": a.id, "b": b.id,
            "actor_a": actor_a.id, "actor_b": actor_b.id, "lector_a": lector_a.id,
            "super": superadmin.id,
            "linea_a": linea_a.id, "linea_b": linea_b.id,
            "linea_global": linea_global.id,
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
#  CONTENCIÓN — `SEC-04-01` · C-1 y C-2 ya aplicadas: el inquilino no escribe el
#  catálogo global y una raza no cuelga de la línea genética de otra empresa
# ══════════════════════════════════════════════════════════════════════════════

async def test_empresa_no_puede_renombrar_raza_global(http_client, esc):
    """`C-1`: renombrar la raza compartida cambiaría lo que ven todas las empresas."""
    nuevo = f"{PREFIJO}RENOMBRADA-{uuid.uuid4().hex[:6]}"

    r = await http_client.put(f"/api/v1/masters/breeds/{esc['raza_global']}",
                              headers=_token(esc["actor_a"]), json={"name": nuevo})
    assert r.status_code == 403, ("renombró la raza global", r.status_code, r.text[:200])

    r = await http_client.get("/api/v1/masters/breeds",
                              params={"limit": 100, "search": nuevo},
                              headers=_token(esc["actor_b"]))
    assert r.status_code == 200, r.text
    assert r.json() == [], "la empresa B ve el nombre nuevo de la raza global"


async def test_empresa_no_puede_dar_de_baja_raza_global(http_client, esc):
    """`C-1`: la baja es lógica (`is_active=False`), y dejaría sin raza a las demás empresas."""
    r = await http_client.delete(f"/api/v1/masters/breeds/{esc['raza_global']}",
                                 headers=_token(esc["actor_a"]))
    assert r.status_code == 403, ("dio de baja la raza global", r.status_code, r.text[:200])
    assert await _cuenta(esc, "SELECT count(*) FROM breeds WHERE id = :i AND is_active",
                         i=esc["raza_global"]) == 1, "la raza global quedó dada de baja"


async def test_empresa_no_puede_crear_raza_global(http_client, esc):
    """`C-1`: una raza creada desde A no lleva `company_id` que la acote: la verían todas."""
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
async def test_empresa_no_puede_editar_ni_dar_de_baja_fase_productiva(http_client, esc, metodo):
    """`C-1`: las fases productivas son el otro catálogo sin `company_id` del CRUD genérico."""
    cabecera = _token(esc["actor_a"])
    url = f"/api/v1/masters/productive-phases/{esc['fase_global']}"
    if metodo == "put":
        r = await http_client.put(
            url, headers=cabecera,
            json={"name": f"{PREFIJO}RENOMBRADA-FASE-{uuid.uuid4().hex[:4]}"})
    else:
        r = await http_client.delete(url, headers=cabecera)
    assert r.status_code == 403, (metodo, "sobre la fase global", r.status_code, r.text[:200])


#: Identificador holgadamente inexistente en los catálogos globales (`2147483000` cabe en
#: `int4`, así que no lo rechaza el parseo de la ruta: llega hasta el servicio).
ID_INEXISTENTE = 2147483000


@pytest.mark.parametrize("metodo", ["put", "delete"])
@pytest.mark.parametrize("entidad", IDS_GLOBALES)
async def test_empresa_recibe_403_y_no_404_sobre_catalogo_global_inexistente(http_client, esc,
                                                                            entidad, metodo):
    """`C-1`: la autoridad global se exige **antes** de resolver la fila, así que el `403`
    tapa al `404` también sobre un id inexistente.

    Un catálogo de plataforma lo lee cualquier empresa: si la comprobación de autoridad
    cayera detrás de `get_by_id`, el `404` de un id inexistente y el `403` de uno existente
    distinguirían qué identificadores hay en el catálogo, que es justo el sondeo que la
    contención evita. El cuerpo del `PUT` es válido para que el `422` del esquema no oculte
    el orden que se fija aquí.
    """
    cabecera = _token(esc["actor_a"])
    url = f"/api/v1/masters/{entidad}/{ID_INEXISTENTE}"
    if metodo == "put":
        r = await http_client.put(url, headers=cabecera,
                                  json={"name": f"{PREFIJO}INEXISTENTE"})
    else:
        r = await http_client.delete(url, headers=cabecera)
    assert r.status_code == 403, (metodo, entidad, "sobre un id inexistente", r.status_code,
                                 r.text[:200])


async def test_raza_no_puede_apuntar_a_la_linea_genetica_de_otra_empresa(http_client, esc):
    """`C-2`: colgar una raza de la línea genética de otra empresa es escritura entre inquilinos.

    Es la misma clase de escritura que `R-59` prohíbe para granja y planta, y no depende de
    `DEC-14`. Para un rol de inquilino la negativa llega antes por `C-1` (`403`: el catálogo
    es global), así que el contrato de la línea genética se fija además con la autoridad
    global, que sí puede escribir razas — `test_autoridad_global_con_empresa_*`.
    """
    nombre = f"{PREFIJO}RAZA-LINEA-B-{uuid.uuid4().hex[:6]}"

    r = await http_client.post("/api/v1/masters/breeds", headers=_token(esc["actor_a"]),
                               json={"name": nombre, "genetic_line_id": esc["linea_b"]})
    assert r.status_code in (400, 403, 404, 422), (
        "se creó una raza apuntando a la línea genética de la empresa B",
        r.status_code, r.text[:200])
    assert await _cuenta(esc, "SELECT count(*) FROM breeds WHERE name = :n", n=nombre) == 0, (
        "la raza quedó creada apuntando a la línea genética de la empresa B")


# ══════════════════════════════════════════════════════════════════════════════
#  CONTROL POSITIVO — la autoridad global administra; la empresa sigue leyendo
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("entidad", IDS_GLOBALES)
async def test_autoridad_global_administra_el_catalogo_global(http_client, esc, entidad):
    """`C-1` no es un cierre del catálogo: la autoridad global lo crea, lo renombra y lo da de baja.

    El alta se hace **sin empresa seleccionada**: `Breed` y `ProductivePhase` no declaran
    `company_id`, así que la autoridad global no necesita situarse en una (`OD-14.a`). La
    edición y la baja sí se hacen con la empresa A seleccionada (`switch-company` / claim del
    token, `OD-14.b`) porque el filtro genérico de inquilino es fail-closed para un actor sin
    empresa efectiva (`OD-14.d`, `R-116`) y la fila no se abre por identificador sin contexto;
    el catálogo no tiene `company_id`, así que el filtro no acota nada una vez hay empresa.
    """
    tabla, _ = CATALOGOS_GLOBALES[entidad]

    r = await http_client.post(f"/api/v1/masters/{entidad}", headers=_token(esc["super"]),
                               json=_cuerpo_nuevo(entidad))
    assert r.status_code == 201, ("alta global", r.status_code, r.text[:200])
    creada = r.json()["id"]
    assert await _cuenta(esc, f"SELECT count(*) FROM {tabla} WHERE id = :i AND is_active",
                         i=creada) == 1, "la autoridad global no pudo crear el catálogo global"

    cabecera = _token(esc["super"], esc["a"])
    nuevo = f"{PREFIJO}RENOMBRADA-{uuid.uuid4().hex[:6]}"
    r = await http_client.put(f"/api/v1/masters/{entidad}/{creada}", headers=cabecera,
                              json={"name": nuevo})
    assert r.status_code == 200, ("renombrada global", r.status_code, r.text[:200])
    assert await _valor(esc, f"SELECT name FROM {tabla} WHERE id = :i", i=creada) == nuevo, (
        "la autoridad global no pudo renombrar el catálogo global")

    r = await http_client.delete(f"/api/v1/masters/{entidad}/{creada}", headers=cabecera)
    assert r.status_code == 204, ("baja global", r.status_code, r.text[:200])
    assert await _cuenta(
        esc, f"SELECT count(*) FROM {tabla} WHERE id = :i AND NOT is_active", i=creada) == 1, (
        "la baja de la autoridad global no dejó la fila inactiva")


@pytest.mark.parametrize("entidad", IDS_GLOBALES)
async def test_empresa_sigue_leyendo_el_catalogo_global(http_client, esc, entidad):
    """`C-1` acota la **escritura**: lista y detalle del catálogo global siguen abiertos a A."""
    cabecera = _token(esc["actor_a"])
    id_global = esc[CATALOGOS_GLOBALES[entidad][1]]
    nombre = esc[NOMBRES_GLOBALES[entidad]]

    r = await http_client.get(f"/api/v1/masters/{entidad}",
                              params={"limit": 100, "search": nombre}, headers=cabecera)
    assert r.status_code == 200, ("listado global", r.status_code, r.text[:200])
    assert id_global in {i["id"] for i in r.json()}, (
        f"la empresa A dejó de ver el catálogo global '{entidad}': {r.text[:200]}")

    r = await http_client.get(f"/api/v1/masters/{entidad}/{id_global}", headers=cabecera)
    assert r.status_code == 200, ("detalle global", r.status_code, r.text[:200])
    assert r.json()["id"] == id_global and r.json()["name"] == nombre, r.text[:200]


async def test_autoridad_global_con_empresa_acepta_la_linea_genetica_propia(http_client, esc):
    """`C-2` · control positivo: con la empresa A seleccionada, la línea de A se acepta.

    La autoridad global es la única que hoy escribe razas (`C-1`), así que es quien fija el
    contrato de `genetic_line_id` en su mitad legítima.
    """
    cabecera = _token(esc["super"], esc["a"])
    nombre = f"{PREFIJO}RAZA-LINEA-A-{uuid.uuid4().hex[:6]}"

    r = await http_client.post("/api/v1/masters/breeds", headers=cabecera,
                               json={"name": nombre, "genetic_line_id": esc["linea_a"]})
    assert r.status_code == 201, ("línea genética de la empresa del actor",
                                  r.status_code, r.text[:200])
    assert await _cuenta(
        esc, "SELECT count(*) FROM breeds WHERE name = :n AND genetic_line_id = :l",
        n=nombre, l=esc["linea_a"]) == 1, "la raza no quedó ligada a la línea genética de A"


async def test_autoridad_global_con_empresa_rechaza_la_linea_genetica_ajena(http_client, esc):
    """`C-2`: con la empresa A seleccionada, la línea de B es inexistente (`BR-07`, `400`).

    En el alta y en la edición: el `PUT` tampoco puede mover una raza a la línea de otra
    empresa. La fila no se crea ni cambia.
    """
    cabecera = _token(esc["super"], esc["a"])
    nombre = f"{PREFIJO}RAZA-LINEA-B-{uuid.uuid4().hex[:6]}"

    r = await http_client.post("/api/v1/masters/breeds", headers=cabecera,
                               json={"name": nombre, "genetic_line_id": esc["linea_b"]})
    assert r.status_code == 400, ("alta con la línea genética de la empresa B",
                                  r.status_code, r.text[:200])
    assert r.json().get("rule") == "BR-07", r.text[:200]
    assert await _cuenta(esc, "SELECT count(*) FROM breeds WHERE name = :n", n=nombre) == 0, (
        "se creó una raza apuntando a la línea genética de la empresa B")

    r = await http_client.put(f"/api/v1/masters/breeds/{esc['raza_global']}", headers=cabecera,
                              json={"genetic_line_id": esc["linea_b"]})
    assert r.status_code == 400, ("edición con la línea genética de la empresa B",
                                  r.status_code, r.text[:200])
    assert r.json().get("rule") == "BR-07", r.text[:200]
    assert await _valor(esc, "SELECT genetic_line_id FROM breeds WHERE id = :i",
                        i=esc["raza_global"]) is None, (
        "la raza global quedó apuntando a la línea genética de la empresa B")


async def test_autoridad_global_sin_empresa_solo_usa_lineas_de_plataforma(http_client, esc):
    """`OD-14.d`: la autoridad global **sin** empresa efectiva no obtiene «todas».

    Solo puede colgar la raza de una línea de plataforma (`company_id NULL`); la de una
    empresa —propia o ajena, sin contexto no hay «propia»— se comporta como inexistente.
    """
    cabecera = _token(esc["super"])
    nombre_ok = f"{PREFIJO}RAZA-LINEA-G-{uuid.uuid4().hex[:6]}"

    r = await http_client.post("/api/v1/masters/breeds", headers=cabecera,
                               json={"name": nombre_ok, "genetic_line_id": esc["linea_global"]})
    assert r.status_code == 201, ("línea genética de plataforma",
                                  r.status_code, r.text[:200])
    assert await _cuenta(
        esc, "SELECT count(*) FROM breeds WHERE name = :n AND genetic_line_id = :l",
        n=nombre_ok, l=esc["linea_global"]) == 1, "la raza no quedó ligada a la línea compartida"

    nombre_ko = f"{PREFIJO}RAZA-LINEA-SIN-{uuid.uuid4().hex[:6]}"
    r = await http_client.post("/api/v1/masters/breeds", headers=cabecera,
                               json={"name": nombre_ko, "genetic_line_id": esc["linea_a"]})
    assert r.status_code == 400, ("autoridad global sin empresa sobre la línea de A",
                                  r.status_code, r.text[:200])
    assert await _cuenta(esc, "SELECT count(*) FROM breeds WHERE name = :n", n=nombre_ko) == 0, (
        "la autoridad global sin empresa creó una raza sobre la línea de una empresa")

