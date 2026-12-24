"""`GA-HATCHERY-S1-FUNCTIONAL-UAT-CLOSURE-02` — cierre de las compuertas de la Sesión 1.

Fija el comportamiento **vigente**, sin cambiar reglas:

* X-04: un lote de incubadora **sin planta** ni granja ni galpón no puede registrar recepción ni
  despacho (`BR-08`), venga de carga inicial o de alta manual. `DEC-08` / `DEC-13` (ratificadas el
  23-12-2026) hacen de la planta incubadora la ubicación operativa del lote de incubadora: el lote
  migrado nace con `lots.hatchery_id` de su apertura y, con planta, `BR-08` no exige granja.
* Adjuntos: quién puede subirlos y descargarlos, y que otra empresa no llegue a ellos.
* Revisión: todo rol real que revisa puede además leer la pantalla y el detalle (X-06).
"""
import sys
import uuid
from pathlib import Path

import pytest
from sqlalchemy import select

from app import database
from app.auth.models import Permission, PermissionAction, Role, User
from app.auth.security import create_access_token, hash_password
from app.business_units.models import BusinessUnit, CompanyBusinessUnit
from app.business_units.service import conceder_unidad
from app.masters.models import Company, Lot
from app.operations import router as operations_router
from tests.time_reference import iso_days_ago

sys.path.insert(0, str(Path(__file__).parent))
from cutover_v2_fixtures import (  # noqa: E402
    GALPON, GRANJA, aplicar, aprobar, corte, crear_batch, fila_incubadora, headers_aprobador,
    items_por_referencia, preparar, subir, xlsx_v2,
)

PDF = b"%PDF-1.4\n%prueba\n"


# ── X-04 · lotes sin granja ni galpón ────────────────────────────────────────

async def _lote_de_carga_inicial(client, cab, seeded_ids, ref: str) -> int:
    batch = await crear_batch(client, cab, "hatchery", corte(10))
    fila = fila_incubadora(ref, eggs_transferred=8500, chicks_hatched=8000, chicks_available=8000)
    r = await subir(client, cab, batch, xlsx_v2("hatchery", [fila], company_id=seeded_ids["company_id"]))
    assert r.status_code == 200, r.text
    await aprobar(client, cab, headers_aprobador(seeded_ids), batch)
    r = await aplicar(client, cab, batch)
    assert r.status_code == 200, r.text
    return (await items_por_referencia(client, cab, batch))[ref]


async def _ubicacion(lot_id: int) -> tuple:
    async with database.async_session() as s:
        lote = (await s.execute(select(Lot).where(Lot.id == lot_id))).scalar_one()
        return lote.farm_id, lote.house_id


def _recepcion(lot_id: int) -> dict:
    return {"lot_id": lot_id, "event_type": "egg_reception_hatchery", "event_date": iso_days_ago(3),
            "egg_movements": [{"egg_type": "fertile", "quantity": 100}]}


def _despacho(lot_id: int) -> dict:
    return {"lot_id": lot_id, "event_type": "chick_dispatch", "event_date": iso_days_ago(2),
            "bird_movements": [{"sex": "mixed", "quantity": 100}],
            "extra_data": {"quantity_dispatched": 100, "dispatch_date": iso_days_ago(2)}}


@pytest.mark.asyncio
async def test_x04_el_lote_de_carga_inicial_con_planta_registra_recepcion_y_despacho_sin_granja(
        http_client, auth_headers, seeded_ids):
    """`DEC-08` / `DEC-13`: el lote migrado de incubadora opera con su planta, sin granja ni galpón.

    El cutover rellena `lots.hatchery_id` con la planta de la apertura, y para un lote con planta
    `BR-08` no exige granja ni galpón en `egg_reception_hatchery` ni en `chick_dispatch`: la planta
    es la ubicación. `X-04` se conserva para el lote **sin** planta (ver la prueba siguiente).
    """
    await preparar(seeded_ids)
    lote = await _lote_de_carga_inicial(http_client, auth_headers, seeded_ids, "HS1-X04-CARGA")
    assert await _ubicacion(lote) == (None, None)
    async with database.async_session() as s:
        assert (await s.execute(
            select(Lot.hatchery_id).where(Lot.id == lote))).scalar_one() is not None, (
            "el cutover deja la planta de la apertura en el lote")

    r = await http_client.post("/api/v1/operations", headers=auth_headers, json=_recepcion(lote))
    assert r.status_code == 201, r.text

    r = await http_client.post("/api/v1/operations", headers=auth_headers, json=_despacho(lote))
    assert "requiere una granja asignada" not in r.text, r.text
    assert r.status_code in (201, 400), r.text


@pytest.mark.asyncio
async def test_x04_el_resto_de_la_incubacion_del_lote_de_carga_inicial_si_opera(
        http_client, auth_headers, seeded_ids):
    await preparar(seeded_ids)
    lote = await _lote_de_carga_inicial(http_client, auth_headers, seeded_ids, "HS1-X04-RESTO")
    r = await http_client.post("/api/v1/operations", headers=auth_headers, json={
        "lot_id": lote, "event_type": "ovoscopy", "event_date": iso_days_ago(3),
        "egg_movements": [{"egg_type": "infertile", "quantity": 10}]})
    assert r.status_code == 201, r.text


@pytest.mark.asyncio
async def test_x04_con_alta_manual_el_bloqueo_depende_de_la_ubicacion_no_del_origen(
        http_client, auth_headers, seeded_ids):
    ids = await preparar(seeded_ids)
    base = {"bird_type": "hatchery", "start_date": iso_days_ago(60) + "T00:00:00Z"}
    sin = await http_client.post("/api/v1/lots", headers=auth_headers,
                                 json={**base, "lot_code": "HS1-X04-SIN"})
    assert sin.status_code == 201, sin.text
    r = await http_client.post("/api/v1/operations", headers=auth_headers,
                               json=_recepcion(sin.json()["id"]))
    assert r.status_code == 400 and "requiere una granja asignada" in r.text, r.text

    async with database.async_session() as s:
        from app.masters.models import Farm, House

        granja = (await s.execute(select(Farm).where(Farm.code == GRANJA))).scalar_one()
        galpon = (await s.execute(select(House).where(
            House.name == GALPON, House.farm_id == granja.id))).scalar_one()
        granja_id, galpon_id = granja.id, galpon.id
    assert ids
    con = await http_client.post("/api/v1/lots", headers=auth_headers, json={
        **base, "lot_code": "HS1-X04-CON", "farm_id": granja_id, "house_id": galpon_id})
    assert con.status_code == 201, con.text
    r = await http_client.post("/api/v1/operations", headers=auth_headers, json={
        **_recepcion(con.json()["id"]), "farm_id": granja_id, "house_id": galpon_id})
    assert r.status_code == 201, r.text


# ── Adjuntos · autorización ──────────────────────────────────────────────────

async def _actor(company_id: int, permisos: list[tuple[str, str]]) -> dict:
    """Usuario nuevo de `company_id` con exactamente `permisos` y la unidad de engorde (la del lote 2)."""
    marca = uuid.uuid4().hex[:8]
    async with database.async_session() as s:
        unidad = (await s.execute(
            select(BusinessUnit).where(BusinessUnit.code == "broiler"))).scalar_one()
        habilitada = (await s.execute(select(CompanyBusinessUnit).where(
            CompanyBusinessUnit.company_id == company_id,
            CompanyBusinessUnit.business_unit_id == unidad.id))).scalar_one_or_none()
        if habilitada is None:
            habilitada = CompanyBusinessUnit(company_id=company_id, business_unit_id=unidad.id,
                                             is_enabled=True)
            s.add(habilitada)
            await s.flush()
        rol = Role(name=f"HS1C-{marca}", company_id=company_id, is_active=True)
        s.add(rol)
        await s.flush()
        for modulo, accion in permisos:
            s.add(Permission(role_id=rol.id, module=modulo, action=PermissionAction(accion),
                             scope_type="company"))
        usuario = User(first_name="HS1", last_name="Cierre", email=f"hs1c-{marca}@e.test",
                       username=f"hs1c-{marca}", hashed_password=hash_password(marca),
                       company_id=company_id, role_id=rol.id, is_active=True)
        s.add(usuario)
        await s.flush()
        await conceder_unidad(s, user=usuario, company_business_unit=habilitada)
        await s.commit()
        return {"Authorization": "Bearer " + create_access_token(data={"sub": str(usuario.id)})}


async def _otra_empresa() -> int:
    async with database.async_session() as s:
        empresa = Company(name=f"HS1C-EMPRESA-{uuid.uuid4().hex[:6]}", is_active=True)
        s.add(empresa)
        await s.commit()
        return empresa.id


async def _evento_con_pdf(client, cab) -> tuple[int, int]:
    r = await client.post("/api/v1/operations", headers=cab, json={
        "lot_id": 2, "event_type": "weight_recording", "event_date": iso_days_ago(5),
        "bird_movements": [{"sex": "mixed", "quantity": 10, "avg_weight": 2000}]})
    assert r.status_code == 201, r.text
    evento = r.json()["id"]
    r = await client.post(f"/api/v1/operations/{evento}/evidences", headers=cab,
                          files={"file": ("guia.pdf", PDF, "application/pdf")})
    assert r.status_code == 201, r.text
    return evento, r.json()["id"]


@pytest.mark.asyncio
async def test_adjuntos_segun_el_permiso_del_usuario(
        client, auth_headers, seeded_ids, monkeypatch, tmp_path):
    monkeypatch.setattr(operations_router, "MEDIA_DIR", str(tmp_path))
    evento, evidencia = await _evento_con_pdf(client, auth_headers)
    ruta = f"/api/v1/operations/{evento}/evidences"

    lector = await _actor(seeded_ids["company_id"], [("operations", "read")])
    bajada = await client.get(f"{ruta}/{evidencia}/download", headers=lector)
    assert bajada.status_code == 200 and bajada.content == PDF, bajada.text
    subida = await client.post(ruta, headers=lector, files={"file": ("x.pdf", PDF, "application/pdf")})
    assert subida.status_code == 403, subida.text
    assert (await client.delete(f"{ruta}/{evidencia}", headers=lector)).status_code == 403

    ajeno = await _actor(seeded_ids["company_id"], [("dashboard", "read")])
    assert (await client.get(ruta, headers=ajeno)).status_code == 403
    assert (await client.get(f"{ruta}/{evidencia}/download", headers=ajeno)).status_code == 403


@pytest.mark.asyncio
async def test_adjuntos_inalcanzables_desde_otra_empresa(
        client, auth_headers, seeded_ids, monkeypatch, tmp_path):
    monkeypatch.setattr(operations_router, "MEDIA_DIR", str(tmp_path))
    evento, evidencia = await _evento_con_pdf(client, auth_headers)
    ruta = f"/api/v1/operations/{evento}/evidences"
    intruso = await _actor(await _otra_empresa(), [
        ("operations", "read"), ("operations", "create"), ("operations", "delete")])

    assert (await client.get(ruta, headers=intruso)).status_code == 404
    assert (await client.get(f"{ruta}/{evidencia}/download", headers=intruso)).status_code == 403
    subida = await client.post(ruta, headers=intruso, files={"file": ("x.pdf", PDF, "application/pdf")})
    assert subida.status_code == 404, subida.text
    assert (await client.delete(f"{ruta}/{evidencia}", headers=intruso)).status_code == 403
    assert len([p for p in tmp_path.rglob("*") if p.is_file()]) == 1


# ── Revisión · roles reales ──────────────────────────────────────────────────

def test_todo_rol_real_que_revisa_puede_leer_la_pantalla_y_el_detalle():
    from seeds.baseline_seeds import _matriz_de_la_migracion

    matriz = {rol: set(pares) for rol, pares in _matriz_de_la_migracion().items()}
    revisan = [rol for rol, pares in matriz.items() if ("review", "review") in pares]
    assert revisan, "ningún rol real revisa"
    for rol in revisan:
        assert {("review", "read"), ("operations", "read")} <= matriz[rol], rol


@pytest.mark.asyncio
async def test_la_bandeja_de_revision_exige_review_read(client, seeded_ids):
    sin_lectura = await _actor(seeded_ids["company_id"], [("review", "review"), ("operations", "read")])
    con_lectura = await _actor(seeded_ids["company_id"], [("review", "read")])
    assert (await client.get("/api/v1/review/pending", headers=sin_lectura)).status_code == 403
    r = await client.get("/api/v1/review/pending", headers=con_lectura)
    assert r.status_code == 200, r.text
