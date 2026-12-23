"""UAT `GA-UAT-HATCHERY-S1` · bloque B — una operación de incubadora no se guarda vacía ni imposible.

`SPEC 021` B1..B5 (HAT-S1-13, 14, 15, 17, 18).
"""
import pytest
from sqlalchemy import func, select

from app import database
from app.masters.models import BirdTypeEnum, Hatchery, Incubator, Lot, LotStatus
from app.operations.models import OperationalEvent
from tests.cutover_v2_fixtures import preparar
from tests.time_reference import recent_event_date

OPS = "/api/v1/operations"


async def _lote(codigo, seeded_ids) -> int:
    async with database.async_session() as s:
        lote = Lot(company_id=seeded_ids["company_id"], lot_code=codigo, origin="NATIVE",
                   bird_type=BirdTypeEnum.HATCHERY, status=LotStatus.ACTIVE, activation_type="normal")
        s.add(lote)
        await s.commit()
        return lote.id


async def _total() -> int:
    async with database.async_session() as s:
        return (await s.execute(select(func.count()).select_from(OperationalEvent))).scalar_one()


async def _rechazado(client, cab, cuerpo):
    antes = await _total()
    r = await client.post(OPS, headers=cab, json=cuerpo)
    assert r.status_code in (400, 422), r.text
    assert await _total() == antes


async def _aceptado(client, cab, cuerpo) -> dict:
    r = await client.post(OPS, headers=cab, json=cuerpo)
    assert r.status_code == 201, r.text
    return r.json()


def _cuerpo(tipo, lot_id=None, **extra):
    base = {"event_type": tipo, "event_date": recent_event_date(), **extra}
    if lot_id is not None:
        base["lot_id"] = lot_id
    return base


@pytest.mark.asyncio
async def test_inspeccion_de_incubadora_necesita_contenido(client, auth_headers, seeded_ids):
    ids = await preparar(seeded_ids)
    await _rechazado(client, auth_headers, _cuerpo("hatchery_inspection"))
    await _rechazado(client, auth_headers, _cuerpo("hatchery_inspection", observations="   "))
    await _rechazado(client, auth_headers, _cuerpo(
        "hatchery_inspection", hatchery_params=[{"hatchery_id": ids["hatchery_id"]}]))
    await _aceptado(client, auth_headers, _cuerpo("hatchery_inspection", observations="Sala limpia"))
    await _aceptado(client, auth_headers, _cuerpo(
        "hatchery_inspection", hatchery_params=[{"temperature": 37.5}]))


@pytest.mark.asyncio
async def test_recepcion_de_huevos_necesita_cantidad(client, auth_headers, seeded_ids):
    lot_id = await _lote("HS1-VAL-REC", seeded_ids)
    ubicacion = {"farm_id": seeded_ids["farm_id"], "house_id": seeded_ids["house_id"]}
    await _rechazado(client, auth_headers, _cuerpo("egg_reception_hatchery", lot_id, **ubicacion))
    await _rechazado(client, auth_headers, _cuerpo(
        "egg_reception_hatchery", lot_id, egg_movements=[{"egg_type": "fertile", "quantity": 0}], **ubicacion))
    await _aceptado(client, auth_headers, _cuerpo(
        "egg_reception_hatchery", lot_id, egg_movements=[{"egg_type": "fertile", "quantity": 100}], **ubicacion))


@pytest.mark.asyncio
@pytest.mark.parametrize("tipo", ["egg_reception_classification", "ovoscopy"])
async def test_clasificacion_y_ovoscopia_necesitan_una_clase(client, auth_headers, seeded_ids, tipo):
    lot_id = await _lote(f"HS1-VAL-{tipo[:6]}", seeded_ids)
    await _rechazado(client, auth_headers, _cuerpo(tipo, lot_id))
    await _rechazado(client, auth_headers, _cuerpo(
        tipo, lot_id, egg_movements=[{"egg_type": "fertile", "quantity": 0}]))
    await _aceptado(client, auth_headers, _cuerpo(
        tipo, lot_id, egg_movements=[{"egg_type": "infertile", "quantity": 5}]))


@pytest.mark.asyncio
async def test_transferencia_necesita_cantidad_positiva(client, auth_headers, seeded_ids):
    ids = await preparar(seeded_ids)
    lot_id = await _lote("HS1-VAL-TRA", seeded_ids)
    await _rechazado(client, auth_headers, _cuerpo("transfer_to_hatcher", lot_id))
    for cantidad in (0, -5):
        await _rechazado(client, auth_headers, _cuerpo(
            "transfer_to_hatcher", lot_id, hatchery_params=[{"quantity_transferred": cantidad}]))
    # `DEC-04` (`RR-37`): la transferencia declara la nacedora de la planta; `HS1-B4` ya se
    # evaluó antes, de modo que los casos de cantidad ≤ 0 siguen midiendo la cantidad.
    await _aceptado(client, auth_headers, _cuerpo(
        "transfer_to_hatcher", lot_id,
        hatchery_params=[{"hatcher_id": ids["hatcher_id"], "quantity_transferred": 50}]))


@pytest.mark.asyncio
async def test_carga_no_admite_filas_negativas(client, auth_headers, seeded_ids):
    lot_id = await _lote("HS1-VAL-CAR", seeded_ids)
    await _aceptado(client, auth_headers, _cuerpo(
        "egg_reception_hatchery", lot_id, farm_id=seeded_ids["farm_id"], house_id=seeded_ids["house_id"],
        egg_movements=[{"egg_type": "fertile", "quantity": 100}]))
    await _rechazado(client, auth_headers, _cuerpo(
        "incubation_load", lot_id,
        hatchery_params=[{"quantity_loaded": -10}, {"quantity_loaded": 20}]))


@pytest.mark.asyncio
async def test_maquina_inactiva_o_de_otra_planta_se_rechaza(client, auth_headers, seeded_ids):
    ids = await preparar(seeded_ids)
    async with database.async_session() as s:
        otra = Hatchery(company_id=seeded_ids["company_id"], name="HS1 Planta B", code="HS1-B")
        inactiva = Incubator(hatchery_id=ids["hatchery_id"], name="HS1 Inactiva", is_active=False)
        s.add_all([otra, inactiva])
        await s.commit()
        otra_id, inactiva_id = otra.id, inactiva.id
    await _rechazado(client, auth_headers, _cuerpo(
        "hatchery_inspection", observations="x", hatchery_params=[{"incubator_id": inactiva_id}]))
    await _rechazado(client, auth_headers, _cuerpo(
        "hatchery_inspection", observations="x",
        hatchery_params=[{"hatchery_id": otra_id, "incubator_id": ids["incubator_id"]}]))


@pytest.mark.asyncio
async def test_edicion_no_vacia_la_inspeccion(client, auth_headers, seeded_ids):
    evento = await _aceptado(client, auth_headers, _cuerpo("hatchery_inspection", observations="Sala limpia"))
    r = await client.put(f"{OPS}/{evento['id']}", headers=auth_headers, json={"observations": ""})
    assert r.status_code in (400, 422), r.text


@pytest.mark.asyncio
async def test_el_despacho_de_pollitos_exige_destino(client, auth_headers, seeded_ids):
    """`OD-10.b`: sin destino no hay traspaso. Regla anterior que ninguna prueba fijaba (mutante M09)."""
    lot_id = await _lote("HS1-V-DEST", seeded_ids)
    r = await client.post("/api/v1/lots/chick-batches", headers=auth_headers,
                          json={"hatchery_lot_id": lot_id, "quantity_dispatched": 10,
                                "dispatch_date": recent_event_date()})
    assert r.status_code == 422, r.text
    assert "destino del despacho es obligatorio" in r.text
