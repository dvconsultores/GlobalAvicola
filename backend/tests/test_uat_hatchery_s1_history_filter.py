"""UAT `GA-UAT-HATCHERY-S1` · bloque E — el filtro de unidad/etapa del historial (HAT-S1-03, 04)."""
import pytest

from app import database
from app.lots.models import LotPhase
from app.masters.models import BirdTypeEnum, Lot, LotStatus
from app.operations.models import EventStatus, EventType, OperationalEvent
from tests.cutover_v2_fixtures import preparar
from tests.time_reference import days_ago


async def _lote(codigo, tipo, seeded_ids, farm_id=None, fases=()) -> int:
    async with database.async_session() as s:
        lote = Lot(company_id=seeded_ids["company_id"], lot_code=codigo, origin="NATIVE",
                   bird_type=tipo, status=LotStatus.ACTIVE, activation_type="normal", farm_id=farm_id)
        s.add(lote)
        await s.flush()
        for fase_id, desde, hasta in fases:
            s.add(LotPhase(lot_id=lote.id, phase_id=fase_id, start_date=days_ago(desde),
                           end_date=None if hasta is None else days_ago(hasta)))
        await s.commit()
        return lote.id


async def _evento(lot_id, seeded_ids, hace=5) -> int:
    async with database.async_session() as s:
        ev = OperationalEvent(company_id=seeded_ids["company_id"], lot_id=lot_id,
                              event_type=EventType.MORTALITY_RECORDING, event_date=days_ago(hace),
                              status=EventStatus.REGISTERED, registered_by_id=seeded_ids["user_admin_id"])
        s.add(ev)
        await s.commit()
        return ev.id


async def _listar(client, cab, **params):
    r = await client.get("/api/v1/operations", headers=cab, params={"limit": 100, **params})
    assert r.status_code == 200, r.text
    return {e["id"] for e in r.json()}, int(r.headers["X-Total-Count"])


@pytest.mark.asyncio
async def test_la_etapa_incubadora_no_muestra_otras_cadenas(client, auth_headers, seeded_ids):
    planta = await _evento(await _lote("HS1-F-INC", BirdTypeEnum.HATCHERY, seeded_ids), seeded_ids)
    engorde = await _evento(await _lote("HS1-F-BRO", BirdTypeEnum.BROILER, seeded_ids), seeded_ids)
    ids, total = await _listar(client, auth_headers, stage="hatchery")
    assert planta in ids and engorde not in ids
    assert total == len(ids)
    ids, _ = await _listar(client, auth_headers, stage="broiler")
    assert engorde in ids and planta not in ids


@pytest.mark.asyncio
async def test_cria_y_produccion_se_separan_por_la_fase_en_la_fecha(client, auth_headers, seeded_ids):
    fases = await preparar(seeded_ids)
    lote = await _lote("HS1-F-REP", BirdTypeEnum.BREEDER, seeded_ids,
                       fases=((fases["CRIA"], 60, 21), (fases["PROD"], 20, None)))
    en_cria = await _evento(lote, seeded_ids, hace=40)
    en_produccion = await _evento(lote, seeded_ids, hace=5)
    ids, _ = await _listar(client, auth_headers, stage="breeder_rearing")
    assert en_cria in ids and en_produccion not in ids
    ids, _ = await _listar(client, auth_headers, stage="breeder_production")
    assert en_produccion in ids and en_cria not in ids


@pytest.mark.asyncio
async def test_la_granja_estrecha_sin_anular_la_etapa(client, auth_headers, seeded_ids):
    granja = seeded_ids["farm_id"]
    engorde = await _evento(await _lote("HS1-F-G1", BirdTypeEnum.BROILER, seeded_ids, farm_id=granja), seeded_ids)
    planta = await _evento(await _lote("HS1-F-G2", BirdTypeEnum.HATCHERY, seeded_ids, farm_id=granja), seeded_ids)
    ids, total = await _listar(client, auth_headers, stage="hatchery", farm_id=granja)
    assert planta in ids and engorde not in ids
    assert total == len(ids)


@pytest.mark.asyncio
async def test_una_etapa_desconocida_se_rechaza(client, auth_headers):
    r = await client.get("/api/v1/operations", headers=auth_headers, params={"stage": "otra"})
    assert r.status_code == 422, r.text
