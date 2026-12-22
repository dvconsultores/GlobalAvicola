"""Matriz de aislamiento entre empresas — catálogos maestros **de empresa** (`company_id`).

`register_crud` (`app/masters/router.py`) genera el CRUD de `/api/v1/masters/<entidad>` y
`MasterService._apply_company_filter` (`app/masters/service.py`) acota cada consulta al
inquilino del actor. Este archivo recorre los **catorce catálogos que sí pertenecen a una
empresa** y comprueba, en los dos sentidos, que la fila de la otra empresa no se ve ni se
toca:

```
LECTURA      listado · búsqueda exacta · detalle por identificador
ESCRITURA    alta con `company_id` ajeno · edición por identificador · baja por identificador
COMPARTIDAS  `mortality-causes` y `cull-causes`: la fila de plataforma (`company_id NULL`)
             se lista desde las dos empresas, pero no se abre ni se edita ni se da de baja
```

Regla esperada: lo ajeno responde `404` —no `403`: para el actor no existe— y la fila ajena
no cambia. `MasterService.create` resuelve la empresa en el servidor (`R-196`/`R-50`), de
modo que el `company_id` que manda el cliente no se impone. La baja es lógica (`204`,
`is_active=false`).

Escenario (prefijo `MTX5-`): empresas A y B, un actor por empresa con
`masters read/create/update/delete` (`scope_type="company"`) y, por cada catálogo, una fila
de A, una de B y —en los dos catálogos con valores de plataforma— una **compartida**.
"""
from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.auth.security import create_access_token
from app.masters.models import (Area, CorrectionType, CullCause, Farm, FarmType,
                                FeedType, GeneticLine, Hatchery, Medication,
                                MortalityCause, ProcessingPlant, RejectionReason,
                                Supplier, Transport, Vaccine)

pytestmark = pytest.mark.asyncio

PREFIJO = "MTX5-"

#: Los catorce catálogos maestros que declaran `company_id` y su configuración mínima.
#:
#:     ruta → (Modelo, campos extra de siembra, cuerpo mínimo de alta, cuerpo de edición)
#:
#: El alta y la edición se declaran **sin** `name`: la prueba lo compone con un sufijo único
#: (`MTX5-<ruta>-…-<hex>`) porque el nombre es justo lo que se busca y lo que se cuenta por
#: SQL. Ninguno de estos catorce `XxxCreate` exige más que `name`, y los `XxxUpdate` admiten
#: `name` suelto; `Farm` es el único con una columna de tipo enumerado (`farm_type`).
CATALOGOS: dict[str, tuple[type, dict, dict, dict]] = {
    "genetic-lines": (GeneticLine, {}, {}, {"name": f"{PREFIJO}HACK-genetic-lines"}),
    "suppliers": (Supplier, {}, {}, {"name": f"{PREFIJO}HACK-suppliers"}),
    "feed-types": (FeedType, {}, {}, {"name": f"{PREFIJO}HACK-feed-types"}),
    "vaccines": (Vaccine, {}, {}, {"name": f"{PREFIJO}HACK-vaccines"}),
    "medications": (Medication, {}, {}, {"name": f"{PREFIJO}HACK-medications"}),
    "transports": (Transport, {}, {}, {"name": f"{PREFIJO}HACK-transports"}),
    "processing-plants": (ProcessingPlant, {}, {},
                          {"name": f"{PREFIJO}HACK-processing-plants"}),
    "rejection-reasons": (RejectionReason, {}, {},
                          {"name": f"{PREFIJO}HACK-rejection-reasons"}),
    "correction-types": (CorrectionType, {}, {},
                         {"name": f"{PREFIJO}HACK-correction-types"}),
    # `Area` no exige `code` ni descripción, y no guarda gerente: la pertenencia del usuario
    # vive en `User.area_id` (`OD-08`). La fila se siembra con lo mínimo.
    "areas": (Area, {}, {}, {"name": f"{PREFIJO}HACK-areas"}),
    # `Farm.farm_type` es un enum: la siembra por ORM lo lleva tipado y el alta por API lo
    # manda como texto, que es lo que acepta `FarmCreate` (`"breeding"` por omisión).
    "farms": (Farm, {"farm_type": FarmType.BREEDING}, {"farm_type": "breeding"},
              {"name": f"{PREFIJO}HACK-farms"}),
    "hatcheries": (Hatchery, {}, {}, {"name": f"{PREFIJO}HACK-hatcheries"}),
    "mortality-causes": (MortalityCause, {}, {}, {"name": f"{PREFIJO}HACK-mortality-causes"}),
    "cull-causes": (CullCause, {}, {}, {"name": f"{PREFIJO}HACK-cull-causes"}),
}
IDS_CATALOGOS = list(CATALOGOS)

#: Los dos catálogos con filas de plataforma (`MasterService._CATALOGOS_CON_COMPARTIDOS`).
COMPARTIDOS = ("mortality-causes", "cull-causes")

#: Tablas de los catorce catálogos. Ninguna cuelga de otra de la lista, así que el orden de
#: borrado no tiene dependencias entre ellas; las que sí tienen hijos (`farms`, `hatcheries`,
#: `genetic-lines` → `lots`/`houses`/`breeds`) se limpian solas porque sólo se borran las
#: filas `MTX5-%`, que no tienen descendencia sembrada.
TABLAS_CATALOGO = [modelo.__tablename__ for modelo, *_ in CATALOGOS.values()]


def _token(user_id: int, company_id: int | None = None) -> dict:
    """Cabecera `Bearer`. `company_id` reclama un contexto de empresa; `R-48` decide si vale."""
    datos: dict = {"sub": str(user_id)}
    if company_id is not None:
        datos["company_id"] = company_id
    return {"Authorization": f"Bearer {create_access_token(data=datos)}"}


@pytest_asyncio.fixture
async def esc(test_database_url):
    """Dos empresas, dos actores y una fila de cada catálogo por empresa.

    ```
    Empresa A   fila MTX5-<ruta>-A-<hex> de los catorce catálogos · ACTOR_A (masters CRUD)
    Empresa B   fila MTX5-<ruta>-B-<hex> de los catorce catálogos · ACTOR_B (masters CRUD)
    PLATAFORMA  fila MTX5-<ruta>-COMP-<hex> con `company_id NULL` en `mortality-causes`
                y en `cull-causes`
    ```

    No hay unidades de negocio ni lotes: estos catálogos no cuelgan de ninguno, y el CRUD
    genérico no acota por unidad (`MasterService` se construye sin `unidades`).
    """
    from app.auth.models import Permission, PermissionAction, Role, User
    from app.auth.security import hash_password
    from app.masters.models import Company

    motor = create_async_engine(test_database_url)
    async with async_sessionmaker(motor, expire_on_commit=False)() as s:
        a = Company(name=f"{PREFIJO}A-{uuid.uuid4().hex[:6]}", is_active=True)
        b = Company(name=f"{PREFIJO}B-{uuid.uuid4().hex[:6]}", is_active=True)
        s.add_all([a, b])
        await s.flush()

        PA = PermissionAction
        permisos = [
            ("masters", PA.READ), ("masters", PA.CREATE),
            ("masters", PA.UPDATE), ("masters", PA.DELETE),
        ]
        rol_a = Role(name=f"{PREFIJO}RolA-{uuid.uuid4().hex[:6]}", company_id=a.id,
                     is_active=True)
        rol_b = Role(name=f"{PREFIJO}RolB-{uuid.uuid4().hex[:6]}", company_id=b.id,
                     is_active=True)
        s.add_all([rol_a, rol_b])
        await s.flush()
        for rol in (rol_a, rol_b):
            for modulo, accion in permisos:
                s.add(Permission(role_id=rol.id, module=modulo, action=accion,
                                 scope_type="company"))
        await s.flush()

        def _usuario(company_id, marca, rol):
            return User(first_name=marca, last_name="Mtx5",
                        email=f"{PREFIJO}{uuid.uuid4().hex[:8]}@globalavicola.com",
                        username=f"{PREFIJO}{marca}-{uuid.uuid4().hex[:6]}",
                        hashed_password=hash_password("x1234567"),
                        company_id=company_id, role_id=rol.id, is_active=True)

        actor_a = _usuario(a.id, "ACTORA", rol_a)
        actor_b = _usuario(b.id, "ACTORB", rol_b)
        s.add_all([actor_a, actor_b])
        await s.flush()

        hexa = uuid.uuid4().hex[:4]
        datos = {
            "url": test_database_url, "a": a.id, "b": b.id,
            "actor_a": actor_a.id, "actor_b": actor_b.id,
        }
        for ruta, (modelo, extra, _alta, _edicion) in CATALOGOS.items():
            fila_a = modelo(company_id=a.id, name=f"{PREFIJO}{ruta}-A-{hexa}",
                            is_active=True, **extra)
            fila_b = modelo(company_id=b.id, name=f"{PREFIJO}{ruta}-B-{hexa}",
                            is_active=True, **extra)
            s.add_all([fila_a, fila_b])
            await s.flush()
            datos[f"{ruta}:a"] = fila_a.id
            datos[f"{ruta}:b"] = fila_b.id
            datos[f"{ruta}:nombre_a"] = fila_a.name
            datos[f"{ruta}:nombre_b"] = fila_b.name
        # Fila de plataforma: la leen las dos empresas, no la escribe ninguna.
        for ruta in COMPARTIDOS:
            modelo = CATALOGOS[ruta][0]
            compartida = modelo(company_id=None, name=f"{PREFIJO}{ruta}-COMP-{hexa}",
                                is_active=True)
            s.add(compartida)
            await s.flush()
            datos[f"{ruta}:comp"] = compartida.id
            datos[f"{ruta}:nombre_comp"] = compartida.name
        await s.commit()
    yield datos

    async with motor.begin() as c:
        p = {"p": f"{PREFIJO}%"}
        sentencias = [
            "DELETE FROM audit_logs WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p)",
            "DELETE FROM audit_logs WHERE user_id IN "
            "(SELECT id FROM users WHERE username LIKE :p)",
            "DELETE FROM notifications WHERE company_id IN "
            "(SELECT id FROM companies WHERE name LIKE :p)",
            # `users.area_id` y `lots.area_id` apuntan a `areas`: se desenganchan antes de
            # borrar las áreas sembradas, para que la limpieza no dependa del orden.
            "UPDATE users SET area_id = NULL WHERE area_id IN "
            "(SELECT id FROM areas WHERE name LIKE :p)",
            "UPDATE lots SET area_id = NULL WHERE area_id IN "
            "(SELECT id FROM areas WHERE name LIKE :p)",
        ]
        sentencias += [f"DELETE FROM {tabla} WHERE name LIKE :p" for tabla in TABLAS_CATALOGO]
        sentencias += [
            "DELETE FROM permissions WHERE role_id IN (SELECT id FROM roles WHERE name LIKE :p)",
            "DELETE FROM users WHERE username LIKE :p",
            "DELETE FROM roles WHERE name LIKE :p",
            "DELETE FROM companies WHERE name LIKE :p",
        ]
        for sql in sentencias:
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


def _tabla(ruta: str) -> str:
    """Nombre de la tabla del catálogo indicado."""
    return CATALOGOS[ruta][0].__tablename__


# ══════════════════════════════════════════════════════════════════════════════
#  1 · Listado — lo ajeno no viaja, en ninguno de los dos sentidos
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("ruta", IDS_CATALOGOS)
async def test_lista_de_cada_empresa_solo_trae_lo_suyo(http_client, esc, ruta):
    """El listado de A trae la fila de A y ninguna de B; y el de B, al revés."""
    for actor, empresa, otra in (("actor_a", "a", "b"), ("actor_b", "b", "a")):
        r = await http_client.get(f"/api/v1/masters/{ruta}", params={"limit": 100},
                                  headers=_token(esc[actor]))
        assert r.status_code == 200, (actor, ruta, r.status_code, r.text[:200])
        ids = {i["id"] for i in r.json()}
        assert esc[f"{ruta}:{empresa}"] in ids, (
            f"{actor} no ve su propia fila de {ruta}")
        assert esc[f"{ruta}:{otra}"] not in ids, (
            f"fuga: el listado de {actor} trae la fila de la empresa {otra} ({ruta})")
        assert esc[f"{ruta}:nombre_{otra}"] not in r.text, (
            f"fuga: viajó el nombre de la fila de la empresa {otra} ({ruta})")


# ══════════════════════════════════════════════════════════════════════════════
#  2 · Búsqueda — `?search=` no es una puerta lateral al dato ajeno
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("ruta", IDS_CATALOGOS)
async def test_busqueda_exacta_no_encuentra_la_ajena(http_client, esc, ruta):
    """Conocer el nombre exacto de la fila ajena no la trae, ni la cuenta del total."""
    for actor, otra in (("actor_a", "b"), ("actor_b", "a")):
        nombre_ajeno = esc[f"{ruta}:nombre_{otra}"]
        r = await http_client.get(f"/api/v1/masters/{ruta}", params={"search": nombre_ajeno},
                                  headers=_token(esc[actor]))
        assert r.status_code == 200, (actor, ruta, r.status_code, r.text[:200])
        assert r.json() == [], (
            f"la búsqueda de {actor} devolvió la fila de {otra} ({ruta}): {r.text[:200]}")
        assert nombre_ajeno not in r.text, (
            f"viajó el nombre de la fila de {otra} ({ruta})")
        assert r.headers.get("X-Total-Count") == "0", (
            f"el recuento delata la fila ajena de {ruta}: {r.headers.get('X-Total-Count')}")


# ══════════════════════════════════════════════════════════════════════════════
#  3 · Detalle por identificador — lo ajeno es inexistente, no «prohibido»
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("ruta", IDS_CATALOGOS)
async def test_detalle_por_id_ajeno_da_404(http_client, esc, ruta):
    """`GET /{ruta}/{id_ajeno}` responde `404` (no `403`) en los dos sentidos."""
    for actor, otra in (("actor_a", "b"), ("actor_b", "a")):
        id_ajeno = esc[f"{ruta}:{otra}"]
        r = await http_client.get(f"/api/v1/masters/{ruta}/{id_ajeno}",
                                  headers=_token(esc[actor]))
        assert r.status_code == 404, (actor, ruta, r.status_code, r.text[:200])


# ══════════════════════════════════════════════════════════════════════════════
#  4 · Edición — 404 y la fila ajena intacta
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("ruta", IDS_CATALOGOS)
async def test_actualizar_id_ajeno_da_404_y_no_cambia(http_client, esc, ruta):
    """`PUT /{ruta}/{id_ajeno}` responde `404` y la fila de B conserva su nombre."""
    cuerpo = CATALOGOS[ruta][3]
    tabla = _tabla(ruta)
    for actor, otra in (("actor_a", "b"), ("actor_b", "a")):
        id_ajeno = esc[f"{ruta}:{otra}"]
        nombre_ajeno = esc[f"{ruta}:nombre_{otra}"]
        r = await http_client.put(f"/api/v1/masters/{ruta}/{id_ajeno}",
                                  headers=_token(esc[actor]), json=cuerpo)
        assert r.status_code == 404, (actor, ruta, r.status_code, r.text[:200])
        assert await _cuenta(
            esc, f"SELECT count(*) FROM {tabla} WHERE id = :i AND name = :n AND is_active",
            i=id_ajeno, n=nombre_ajeno) == 1, (
                f"la fila de {otra} en {ruta} quedó tocada por {actor}")


# ══════════════════════════════════════════════════════════════════════════════
#  5 · Baja — 404 y la fila ajena sigue activa
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("ruta", IDS_CATALOGOS)
async def test_baja_id_ajeno_da_404_y_no_cambia(http_client, esc, ruta):
    """`DELETE` sobre lo ajeno responde `404`; la baja propia es lógica (`is_active=false`)."""
    tabla = _tabla(ruta)
    for actor, otra in (("actor_a", "b"), ("actor_b", "a")):
        id_ajeno = esc[f"{ruta}:{otra}"]
        nombre_ajeno = esc[f"{ruta}:nombre_{otra}"]
        r = await http_client.delete(f"/api/v1/masters/{ruta}/{id_ajeno}",
                                     headers=_token(esc[actor]))
        assert r.status_code == 404, (actor, ruta, r.status_code, r.text[:200])
        assert await _cuenta(
            esc, f"SELECT count(*) FROM {tabla} WHERE id = :i AND name = :n AND is_active",
            i=id_ajeno, n=nombre_ajeno) == 1, (
                f"la fila de {otra} en {ruta} quedó dada de baja por {actor}")


# ══════════════════════════════════════════════════════════════════════════════
#  6 · Alta — el `company_id` del cliente no impone la empresa
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("ruta", IDS_CATALOGOS)
async def test_alta_con_company_id_ajeno_no_deja_fila_en_b(http_client, esc, ruta):
    """`R-196`/`R-50`: la empresa de la fila la resuelve el servidor, no el cuerpo.

    Los catorce `XxxCreate` declaran `company_id` como opcional —`FarmCreate` y
    `HatcheryCreate` incluidas, donde la columna es `NOT NULL`—, así que el campo se manda
    siempre y no hace falta omitirlo. Lo que importa no es el código de respuesta, sino que
    ninguna fila quede con la empresa ajena: si el alta sale bien, la fila es de A.
    """
    _modelo, _extra, cuerpo_minimo, _edicion = CATALOGOS[ruta]
    tabla = _tabla(ruta)
    nombre = f"{PREFIJO}{ruta}-ALTA-{uuid.uuid4().hex[:6]}"
    antes = await _cuenta(esc, f"SELECT count(*) FROM {tabla} WHERE name = :n", n=nombre)
    assert antes == 0, f"el nombre del alta ya existía en {tabla}"

    r = await http_client.post(f"/api/v1/masters/{ruta}", headers=_token(esc["actor_a"]),
                               json={**cuerpo_minimo, "name": nombre, "company_id": esc["b"]})

    en_b = await _cuenta(
        esc, f"SELECT count(*) FROM {tabla} WHERE name = :n AND company_id = :b",
        n=nombre, b=esc["b"])
    assert en_b == 0, f"la fila creada desde A quedó asignada a la empresa B ({ruta})"

    if r.status_code >= 400:
        assert r.status_code in (400, 403, 422), (ruta, r.status_code, r.text[:200])
        return

    assert r.status_code == 201, (ruta, r.status_code, r.text[:200])
    empresa = await _valor(esc, f"SELECT company_id FROM {tabla} WHERE name = :n", n=nombre)
    assert empresa == esc["a"], (
        f"la fila quedó en la empresa {empresa}; el actor es de la empresa {esc['a']} ({ruta})")


# ══════════════════════════════════════════════════════════════════════════════
#  7 · Filas de plataforma — se leen, no se escriben
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("ruta", COMPARTIDOS)
async def test_compartida_se_lee_pero_no_se_escribe(http_client, esc, ruta):
    """La fila compartida (`company_id NULL`) se lista en A y en B; no se toca desde ninguna.

    `MasterService.get_all` pasa `incluir_compartidos=True` —de ahí que se liste—, pero el
    detalle, la edición y la baja no lo pasan, así que la fila de plataforma acaba en `404`
    por la misma vía que cualquier fila ajena.
    """
    tabla = _tabla(ruta)
    id_comp = esc[f"{ruta}:comp"]
    nombre_comp = esc[f"{ruta}:nombre_comp"]

    for actor in ("actor_a", "actor_b"):
        r = await http_client.get(f"/api/v1/masters/{ruta}",
                                  params={"limit": 100, "search": nombre_comp},
                                  headers=_token(esc[actor]))
        assert r.status_code == 200, (actor, ruta, r.status_code, r.text[:200])
        assert id_comp in {i["id"] for i in r.json()}, (
            f"{actor} no ve la fila compartida de {ruta}")

    cabecera = _token(esc["actor_a"])

    r = await http_client.get(f"/api/v1/masters/{ruta}/{id_comp}", headers=cabecera)
    assert r.status_code == 404, ("detalle de la compartida", ruta, r.status_code, r.text[:200])

    r = await http_client.put(f"/api/v1/masters/{ruta}/{id_comp}", headers=cabecera,
                              json=CATALOGOS[ruta][3])
    assert r.status_code == 404, ("edición de la compartida", ruta, r.status_code, r.text[:200])

    r = await http_client.delete(f"/api/v1/masters/{ruta}/{id_comp}", headers=cabecera)
    assert r.status_code == 404, ("baja de la compartida", ruta, r.status_code, r.text[:200])

    assert await _cuenta(
        esc,
        f"SELECT count(*) FROM {tabla} WHERE id = :i AND name = :n AND is_active "
        "AND company_id IS NULL",
        i=id_comp, n=nombre_comp) == 1, f"la fila compartida de {ruta} quedó tocada"
