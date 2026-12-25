"""UAT `GA-UAT-HATCHERY-S1` · bloque C — corregir una cantidad de aves no rompe el saldo.

`SPEC 021` C1..C3 (HAT-S1-11 · X-01): despacho de pollitos, nacimiento ya consumido y `BR-21`.
"""
import uuid

import pytest

from app import database
from app.masters.models import BirdTypeEnum, Farm, FarmType, Lot, LotStatus
from tests.owner_decisions_support import tipo_de_correccion
from tests.time_reference import recent_event_date


async def _lote(codigo, seeded_ids) -> int:
    async with database.async_session() as s:
        lote = Lot(company_id=seeded_ids["company_id"], lot_code=codigo, origin="NATIVE",
                   bird_type=BirdTypeEnum.HATCHERY, status=LotStatus.ACTIVE, activation_type="normal")
        s.add(lote)
        await s.commit()
        return lote.id


async def _granja_destino(seeded_ids) -> int:
    """`DEC-06` · `RR-42`: una granja **propia y nueva por despacho**.

    El despacho de pollitos declara su granja destino y el emparejamiento despacho↔recepción se
    hace por esa granja: no se reutiliza la granja sembrada —compartida con el resto de la
    suite—, que cruzaría vínculos entre casos.
    """
    async with database.async_session() as s:
        granja = Farm(company_id=seeded_ids["company_id"],
                      name=f"HS1-COR FDA-{uuid.uuid4().hex[:6]}",
                      code=f"HS1-COR-FD-{uuid.uuid4().hex[:6].upper()}",
                      farm_type=FarmType.FATTENING, is_active=True)
        s.add(granja)
        await s.commit()
        return granja.id


async def _alta(client, cab, cuerpo):
    r = await client.post("/api/v1/operations", headers=cab, json=cuerpo)
    assert r.status_code == 201, r.text
    return r.json()


async def _nacimiento(client, cab, lot_id, nacidos, sanos, debiles=0):
    return await _alta(client, cab, {
        "lot_id": lot_id, "event_type": "birth_registration", "event_date": recent_event_date(),
        "chicks_healthy": sanos, "chicks_weak": debiles,
        "bird_movements": [{"sex": "mixed", "quantity": nacidos}]})


async def _despacho(client, cab, lot_id, seeded_ids, cantidad):
    # `DEC-06` · `RR-42`: el despacho de pollitos declara su granja destino, propia y nueva.
    return await _alta(client, cab, {
        "lot_id": lot_id, "event_type": "chick_dispatch", "event_date": recent_event_date(),
        "farm_id": seeded_ids["farm_id"], "house_id": seeded_ids["house_id"],
        "destination_farm_id": await _granja_destino(seeded_ids),
        "bird_movements": [{"sex": "mixed", "quantity": cantidad}]})


async def _corregir(client, cab, evento, valor):
    campos = await client.get(f"/api/v1/corrections/events/{evento['id']}/correctable-fields", headers=cab)
    assert campos.status_code == 200, campos.text
    nombre = next(c["field_name"] for c in campos.json()
                  if c["field_name"].endswith(".quantity") and c["row_id"] is not None)
    return await client.post("/api/v1/corrections", headers=cab, json={
        "event_id": evento["id"], "field_name": nombre,
        "corrected_value": str(valor), "reason": "Error de digitación",
        "correction_type_id": await tipo_de_correccion(client, cab)})


async def _detalle(client, cab, event_id):
    r = await client.get(f"/api/v1/operations/{event_id}", headers=cab)
    assert r.status_code == 200, r.text
    return r.json()


async def _intacto(client, cab, evento, cantidad):
    d = await _detalle(client, cab, evento["id"])
    assert d["bird_movements"][0]["quantity"] == cantidad
    assert d["status"] == evento["status"]


@pytest.mark.asyncio
async def test_despacho_no_supera_los_pollitos_viables(client, auth_headers, seeded_ids):
    lot_id = await _lote("HS1-COR-DES", seeded_ids)
    await _nacimiento(client, auth_headers, lot_id, 100, 90)
    despacho = await _detalle(client, auth_headers, (
        await _despacho(client, auth_headers, lot_id, seeded_ids, 80))["id"])
    r = await _corregir(client, auth_headers, despacho, 150)
    assert r.status_code == 400, r.text
    await _intacto(client, auth_headers, despacho, 80)
    r = await _corregir(client, auth_headers, despacho, 90)
    assert r.status_code == 201, r.text


@pytest.mark.asyncio
async def test_bajar_un_nacimiento_ya_despachado_no_deja_saldo_negativo(client, auth_headers, seeded_ids):
    lot_id = await _lote("HS1-COR-NAC", seeded_ids)
    nacimiento = await _detalle(client, auth_headers, (
        await _nacimiento(client, auth_headers, lot_id, 100, 40))["id"])
    await _despacho(client, auth_headers, lot_id, seeded_ids, 80)
    r = await _corregir(client, auth_headers, nacimiento, 50)
    assert r.status_code == 400, r.text
    await _intacto(client, auth_headers, nacimiento, 100)


@pytest.mark.asyncio
async def test_br21_se_revalida_al_corregir_el_nacimiento(client, auth_headers, seeded_ids):
    lot_id = await _lote("HS1-COR-BR21", seeded_ids)
    nacimiento = await _detalle(client, auth_headers, (
        await _nacimiento(client, auth_headers, lot_id, 100, 90, 10))["id"])
    r = await _corregir(client, auth_headers, nacimiento, 50)
    assert r.status_code == 400, r.text
    await _intacto(client, auth_headers, nacimiento, 100)
    r = await _corregir(client, auth_headers, nacimiento, 200)
    assert r.status_code == 201, r.text
