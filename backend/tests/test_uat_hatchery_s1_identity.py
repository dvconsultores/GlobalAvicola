"""UAT `GA-UAT-HATCHERY-S1` · A1 — identidad de la planta incubadora, resuelta en lectura.

Un lote de planta (`bird_type = hatchery`) no tiene granja ni nave: tiene planta, incubadora
y nacedora. El nombre de la planta (`farm_name`) y el de la máquina (`house_name`) se
resuelven **al leer** —`HatcheryParams` del evento y `HatcheryOpening` del lote—, sin
migración, sin escribir en las filas y sin casar nada por nombre.

Trazabilidad: `spec 020 · HS1-A1`; `operations.enrichment.anotar_nombres`.
"""
from __future__ import annotations

import pytest
from sqlalchemy import select, text

from app import database
from app.lots.models import OpeningBalance
from app.masters.models import BirdTypeEnum, Farm, Hatchery, House, Incubator, Lot, LotStatus
from app.operations.enrichment import anotar_nombres, anotar_nombres_de_lotes, ubicacion_de_lote
from app.operations.models import (
    EventStatus,
    EventType,
    HatcheryParams,
    OperationalEvent,
)
from tests.cutover_v2_fixtures import preparar
from tests.time_reference import days_ago

#: Lote sembrado por la suite: reproductoras, con granja y nave asignadas.
LOTE_REPRODUCTORAS = 2

#: Patrón de inserción de la apertura de planta (`tests/test_cutover_hatchery_v4.py` §505-518).
_INSERT_APERTURA = text(
    "INSERT INTO hatchery_openings (opening_id, lot_id, hatchery_id, reception_date, "
    "eggs_received, eggs_set, eggs_transferred, eggs_discarded, eggs_received_status, "
    "eggs_set_status, eggs_transferred_status, eggs_discarded_status, set_date_status, "
    "expected_hatch_date_status) VALUES (:opening_id, :lot_id, :hatchery_id, :recepcion, "
    "10000, 9000, 0, 0, 'KNOWN', 'KNOWN', 'KNOWN', 'KNOWN', 'KNOWN', 'KNOWN')"
)

# ── Helpers ──────────────────────────────────────────────────────────────────

async def _nombre_planta(hatchery_id: int) -> str:
    async with database.async_session() as s:
        return (await s.execute(
            select(Hatchery.name).where(Hatchery.id == hatchery_id))).scalar_one()


async def _nombre_maquina(modelo, maquina_id: int) -> str:
    async with database.async_session() as s:
        return (await s.execute(
            select(modelo.name).where(modelo.id == maquina_id))).scalar_one()


async def _lote_de_planta(codigo: str, ids: dict, seeded_ids: dict, *,
                          con_apertura: bool = True) -> int:
    """Lote de planta incubadora **sin granja ni nave**; opcionalmente con su apertura."""
    empresa = seeded_ids["company_id"]
    async with database.async_session() as s:
        lote = Lot(company_id=empresa, lot_code=codigo, origin="NATIVE",
                   bird_type=BirdTypeEnum.HATCHERY, status=LotStatus.ACTIVE,
                   activation_type="normal")
        s.add(lote)
        await s.flush()
        if con_apertura:
            apertura = OpeningBalance(lot_id=lote.id, activation_date=days_ago(30),
                                      phase_at_activation_id=ids["INCUB"],
                                      activated_by_id=seeded_ids["user_admin_id"])
            s.add(apertura)
            await s.flush()
            await s.execute(_INSERT_APERTURA, {
                "opening_id": apertura.id, "lot_id": lote.id,
                "hatchery_id": ids["hatchery_id"], "recepcion": days_ago(120)})
        await s.commit()
        return lote.id


async def _evento(lot_id: int, seeded_ids: dict, *, tipo=EventType.INCUBATION_LOAD, **extra) -> int:
    """Evento insertado por ORM: no depende de las reglas de saldo del servicio."""
    async with database.async_session() as s:
        ev = OperationalEvent(company_id=seeded_ids["company_id"], lot_id=lot_id,
                              event_type=tipo, event_date=days_ago(5),
                              status=EventStatus.REGISTERED,
                              registered_by_id=seeded_ids["user_admin_id"], **extra)
        s.add(ev)
        await s.commit()
        return ev.id

# ── (1) · lote de carga inicial sin granja ───────────────────────────────────

@pytest.mark.asyncio
async def test_lote_de_planta_sin_granja_muestra_el_nombre_de_la_planta(
        client, auth_headers, seeded_ids):
    """Carga inicial de incubadora: sin `farm_id`/`house_id`, pero reconocible."""
    ids = await preparar(seeded_ids)
    nombre_planta = await _nombre_planta(ids["hatchery_id"])
    lot_id = await _lote_de_planta("HS1-ID-1", ids, seeded_ids)

    async with database.async_session() as s:
        lote = await s.get(Lot, lot_id)
        assert (lote.farm_id, lote.house_id) == (None, None)
        await anotar_nombres_de_lotes(s, [lote])
        assert lote.farm_name == nombre_planta
        assert lote.house_name is None
        assert await ubicacion_de_lote(s, lote) == (nombre_planta, None)

    r = await client.get(f"/api/v1/lots/{lot_id}", headers=auth_headers)
    assert r.status_code == 200, r.text
    detalle = r.json()
    assert detalle["farm_id"] is None
    assert detalle["farm_name"] == nombre_planta
    assert detalle["house_name"] is None


# ── (2) · `incubation_load` sin granja ───────────────────────────────────────

@pytest.mark.asyncio
async def test_evento_de_incubacion_sin_granja_muestra_planta_y_tipo_de_ave(
        client, auth_headers, seeded_ids):
    """Un `incubation_load` sin `farm_id` sobre lote de planta: planta y `lot_bird_type`."""
    ids = await preparar(seeded_ids)
    nombre_planta = await _nombre_planta(ids["hatchery_id"])
    lot_id = await _lote_de_planta("HS1-ID-2", ids, seeded_ids)
    evento_id = await _evento(lot_id, seeded_ids)

    async with database.async_session() as s:
        ev = await s.get(OperationalEvent, evento_id)
        assert ev.farm_id is None
        await anotar_nombres(s, [ev])
        assert ev.farm_name == nombre_planta
        assert ev.house_name is None
        assert ev.lot_bird_type == "hatchery"

    r = await client.get(f"/api/v1/operations/{evento_id}", headers=auth_headers)
    assert r.status_code == 200, r.text
    detalle = r.json()
    assert detalle["farm_name"] == nombre_planta
    assert detalle["lot_bird_type"] == "hatchery"

# ── (3) · la planta que declara el evento prevalece ──────────────────────────

@pytest.mark.asyncio
async def test_hatchery_params_de_otra_planta_prevalece(client, auth_headers, seeded_ids):
    """Lo que el evento declara manda sobre la apertura del lote; la máquina da la nave."""
    ids = await preparar(seeded_ids)
    empresa = seeded_ids["company_id"]
    lot_id = await _lote_de_planta("HS1-ID-3", ids, seeded_ids)
    evento_id = await _evento(lot_id, seeded_ids)
    nombre_incubadora = await _nombre_maquina(Incubator, ids["incubator_id"])

    async with database.async_session() as s:
        planta_b = Hatchery(company_id=empresa, name="HS1 Planta B", code="HS1-PLANTA-B",
                            is_active=True)
        s.add(planta_b)
        await s.flush()
        s.add(HatcheryParams(event_id=evento_id, hatchery_id=planta_b.id,
                             incubator_id=ids["incubator_id"]))
        await s.commit()

    async with database.async_session() as s:
        ev = await s.get(OperationalEvent, evento_id)
        await anotar_nombres(s, [ev])
        assert ev.farm_name == "HS1 Planta B"
        assert ev.house_name == nombre_incubadora

    r = await client.get(f"/api/v1/operations/{evento_id}", headers=auth_headers)
    assert r.status_code == 200, r.text
    detalle = r.json()
    assert detalle["farm_name"] == "HS1 Planta B"
    assert detalle["house_name"] == nombre_incubadora


# ── (4) · sin granja ni apertura: `None`, nunca un id ni un nombre inventado ──

@pytest.mark.asyncio
async def test_lote_de_planta_sin_granja_ni_apertura_queda_en_none(
        client, auth_headers, seeded_ids):
    ids = await preparar(seeded_ids)
    lot_id = await _lote_de_planta("HS1-ID-4", ids, seeded_ids, con_apertura=False)
    evento_id = await _evento(lot_id, seeded_ids)

    async with database.async_session() as s:
        lote = await s.get(Lot, lot_id)
        await anotar_nombres_de_lotes(s, [lote])
        assert (lote.farm_name, lote.house_name) == (None, None)
        assert await ubicacion_de_lote(s, lote) == (None, None)
        ev = await s.get(OperationalEvent, evento_id)
        await anotar_nombres(s, [ev])
        assert (ev.farm_name, ev.house_name) == (None, None)
        assert ev.lot_bird_type == "hatchery"

    r = await client.get(f"/api/v1/lots/{lot_id}", headers=auth_headers)
    assert r.status_code == 200, r.text
    assert r.json()["farm_name"] is None

# ── (5) · el evento de granja no cambia ──────────────────────────────────────

@pytest.mark.asyncio
async def test_evento_de_reproductoras_no_cambia(client, auth_headers, seeded_ids):
    """Fuera de incubadora la identidad sigue saliendo de `farm_id`/`house_id`."""
    async with database.async_session() as s:
        lote = await s.get(Lot, LOTE_REPRODUCTORAS)
        farm_id, house_id, bird_type = lote.farm_id, lote.house_id, lote.bird_type
        nombre_granja = (await s.execute(
            select(Farm.name).where(Farm.id == farm_id))).scalar_one()
        nombre_nave = (await s.execute(
            select(House.name).where(House.id == house_id))).scalar_one()

    evento_id = await _evento(LOTE_REPRODUCTORAS, seeded_ids, tipo=EventType.VACCINATION,
                              farm_id=farm_id, house_id=house_id)

    async with database.async_session() as s:
        ev = await s.get(OperationalEvent, evento_id)
        await anotar_nombres(s, [ev])
        assert ev.farm_name == nombre_granja
        assert ev.house_name == nombre_nave
        assert ev.lot_bird_type == getattr(bird_type, "value", bird_type)
        assert ev.lot_bird_type != "hatchery"

    r = await client.get(f"/api/v1/operations/{evento_id}", headers=auth_headers)
    assert r.status_code == 200, r.text
    detalle = r.json()
    assert detalle["farm_name"] == nombre_granja
    assert detalle["house_name"] == nombre_nave


# ── (6) · el reporte del lote muestra la planta como `farm_name` ──────────────

@pytest.mark.asyncio
async def test_reporte_de_lote_de_planta_muestra_el_nombre_de_la_planta(
        client, auth_headers, seeded_ids):
    ids = await preparar(seeded_ids)
    nombre_planta = await _nombre_planta(ids["hatchery_id"])
    lot_id = await _lote_de_planta("HS1-ID-6", ids, seeded_ids)

    r = await client.get(f"/api/v1/reports/lot/{lot_id}", headers=auth_headers)
    assert r.status_code == 200, r.text
    assert r.json()["lot"]["farm_name"] == nombre_planta


# ── (7) · el listado de operaciones filtra por la granja del lote ─────────────

@pytest.mark.asyncio
async def test_listado_de_operaciones_filtra_por_granja_aunque_el_evento_no_la_traiga(
        client, auth_headers, seeded_ids):
    """`farm_id` en el evento o, si no lo guardó, la granja de su lote."""
    ids = await preparar(seeded_ids)
    farm_id = seeded_ids["farm_id"]
    lot_con_granja = await _lote_de_planta("HS1-ID-7A", ids, seeded_ids)
    lot_sin_granja = await _lote_de_planta("HS1-ID-7B", ids, seeded_ids)
    async with database.async_session() as s:
        lote = await s.get(Lot, lot_con_granja)
        lote.farm_id = farm_id
        await s.commit()

    evento_con_granja = await _evento(lot_con_granja, seeded_ids)
    evento_sin_granja = await _evento(lot_sin_granja, seeded_ids)

    r = await client.get(f"/api/v1/operations?farm_id={farm_id}&limit=100",
                         headers=auth_headers)
    assert r.status_code == 200, r.text
    devueltos = {item["id"] for item in r.json()}
    assert evento_con_granja in devueltos
    assert evento_sin_granja not in devueltos


# ── (8) · la bandeja de revisión filtra por la granja del lote ────────────────

@pytest.mark.asyncio
async def test_bandeja_de_revision_filtra_por_granja_aunque_el_evento_no_la_traiga(
        client, auth_headers, seeded_ids):
    ids = await preparar(seeded_ids)
    farm_id = seeded_ids["farm_id"]
    lot_con_granja = await _lote_de_planta("HS1-ID-8A", ids, seeded_ids)
    lot_sin_granja = await _lote_de_planta("HS1-ID-8B", ids, seeded_ids)
    async with database.async_session() as s:
        lote = await s.get(Lot, lot_con_granja)
        lote.farm_id = farm_id
        await s.commit()

    evento_con_granja = await _evento(lot_con_granja, seeded_ids)
    evento_sin_granja = await _evento(lot_sin_granja, seeded_ids)

    r = await client.get(f"/api/v1/review/pending?farm_id={farm_id}&limit=100",
                         headers=auth_headers)
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    devueltos = {item["id"] for item in cuerpo["events"]}
    assert evento_con_granja in devueltos
    assert evento_sin_granja not in devueltos


# ── (6) · la máquina que declara el evento prevalece sobre la nave del lote ──

@pytest.mark.asyncio
async def test_la_maquina_declarada_prevalece_sobre_la_nave(client, auth_headers, seeded_ids):
    """Lote con granja y nave: en una carga se ve la incubadora elegida, no la nave heredada."""
    ids = await preparar(seeded_ids)
    lot_id = await _lote_de_planta("HS1-ID-9", ids, seeded_ids, con_apertura=False)
    evento_id = await _evento(lot_id, seeded_ids, farm_id=seeded_ids["farm_id"],
                              house_id=seeded_ids["house_id"])
    nombre_incubadora = await _nombre_maquina(Incubator, ids["incubator_id"])
    async with database.async_session() as s:
        s.add(HatcheryParams(event_id=evento_id, incubator_id=ids["incubator_id"]))
        await s.commit()

    r = await client.get(f"/api/v1/operations/{evento_id}", headers=auth_headers)
    assert r.status_code == 200, r.text
    assert r.json()["house_name"] == nombre_incubadora


# ── (10) · cierre 02: la incubadora *destino* no es la granja del evento ─────

async def _con_parametros(evento_id: int, ids: dict) -> None:
    async with database.async_session() as s:
        s.add(HatcheryParams(event_id=evento_id, hatchery_id=ids["hatchery_id"],
                             incubator_id=ids["incubator_id"]))
        await s.commit()


async def _ubicacion_del_lote_de_reproductoras() -> tuple[int, int, str, str]:
    async with database.async_session() as s:
        lote = await s.get(Lot, LOTE_REPRODUCTORAS)
        granja = await s.get(Farm, lote.farm_id)
        nave = await s.get(House, lote.house_id)
        return granja.id, nave.id, granja.name, nave.name


@pytest.mark.asyncio
@pytest.mark.parametrize("tipo", [EventType.EGG_DISPATCH, EventType.WEIGHT_RECORDING])
async def test_parametros_de_incubadora_no_convierten_un_evento_de_granja_en_de_planta(
        client, auth_headers, seeded_ids, tipo):
    """El despacho de huevos guarda la incubadora **destino**: el origen sigue siendo la granja."""
    ids = await preparar(seeded_ids)
    farm_id, house_id, granja, nave = await _ubicacion_del_lote_de_reproductoras()
    evento_id = await _evento(LOTE_REPRODUCTORAS, seeded_ids, tipo=tipo,
                              farm_id=farm_id, house_id=house_id)
    await _con_parametros(evento_id, ids)

    detalle = (await client.get(f"/api/v1/operations/{evento_id}", headers=auth_headers)).json()
    assert (detalle["farm_name"], detalle["house_name"]) == (granja, nave)


@pytest.mark.asyncio
async def test_una_operacion_de_incubacion_muestra_la_planta_aunque_el_lote_sea_de_otra_cadena(
        client, auth_headers, seeded_ids):
    ids = await preparar(seeded_ids)
    farm_id, house_id, _granja, _nave = await _ubicacion_del_lote_de_reproductoras()
    evento_id = await _evento(LOTE_REPRODUCTORAS, seeded_ids, tipo=EventType.INCUBATION_LOAD,
                              farm_id=farm_id, house_id=house_id)
    await _con_parametros(evento_id, ids)

    detalle = (await client.get(f"/api/v1/operations/{evento_id}", headers=auth_headers)).json()
    assert detalle["farm_name"] == await _nombre_planta(ids["hatchery_id"])
    assert detalle["house_name"] == await _nombre_maquina(Incubator, ids["incubator_id"])
