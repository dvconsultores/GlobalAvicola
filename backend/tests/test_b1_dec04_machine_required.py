"""`B2` · `DEC-04` (`HAT-S2-04` / `HAT-S2-06`) — la máquina de la planta en la carga y la transferencia.

Decisión **ratificada por la propietaria el 23-12-2026** (`DEC-04`,
`audit/ga-owner-domain-decisions-sec04-uat-enablement-05/FICHAS_CONSOLIDADAS_V2.md`). Para los
registros **nuevos**:

* la carga de incubación (`incubation_load`) exige una **incubadora** (`incubator_id`);
* la transferencia a nacedora (`transfer_to_hatcher`) exige una **nacedora** (`hatcher_id`);
* la máquina es de la planta del evento: si la fila no declara `hatchery_id`, la planta se
  deriva de la máquina para persistirla — no se inventa ninguna máquina ni ninguna planta
  «no identificada»;
* incubadora y nacedora son distintas e intercambiables NO: la carga no acepta `hatcher_id`
  como sustituto ni la transferencia `incubator_id`.

Regla nueva en el código: `RR-37`, con el mensaje exacto en español de cada operación.

**No es retroactiva**: los eventos ya existentes sin máquina, las aperturas históricas y la
carga inicial/cutover (que escribe sus filas directamente, sin pasar por este servicio) siguen
legibles y **editables** sin exigir máquina; el contrato de edición no transporta
`hatchery_params`, de modo que la regla no tiene guarda de edición (`DEC04-15`). Las reglas
anteriores no se debilitan: `SPEC 021 B5` (`BR-07`: máquina
informada activa y de la planta declarada) y el aislamiento de maestros por empresa
(`verificar_catalogos_del_evento`, también `BR-07`) se aplican antes.

Casos: `DEC04-01..17`.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import func, select, text

from app import database
from app.masters.models import BirdTypeEnum, Hatcher, Hatchery, Incubator, Lot, LotStatus
from app.operations.models import EventType, OperationalEvent
from tests.cutover_v2_fixtures import preparar
from tests.test_uat_s2_owner_decisions_a import _detalle, _evento_historico
from tests.time_reference import days_ago, recent_event_date

OPS = "/api/v1/operations"

#: `RR-37`: los dos mensajes, tal cual los lee quien registra.
MENSAJE_CARGA = "Seleccione la incubadora de la planta para registrar la carga de incubación"
MENSAJE_TRANSFERENCIA = "Seleccione la nacedora de la planta para registrar la transferencia a nacedora"
REGLA = "RR-37"


# ══════════════════════════════════════════════════════════════════════════════
#  Helpers
# ══════════════════════════════════════════════════════════════════════════════

def _cuerpo(tipo: str, lot_id: int, **extra) -> dict:
    return {"event_type": tipo, "event_date": recent_event_date(), "lot_id": lot_id, **extra}


async def _lote_de_planta(codigo: str, seeded_ids) -> int:
    """Lote de planta incubadora, sin granja ni nave (patrón de `test_uat_hatchery_s1_validations`)."""
    async with database.async_session() as s:
        lote = Lot(company_id=seeded_ids["company_id"],
                   lot_code=f"{codigo}-{uuid.uuid4().hex[:6].upper()}", origin="NATIVE",
                   bird_type=BirdTypeEnum.HATCHERY, status=LotStatus.ACTIVE,
                   activation_type="normal")
        s.add(lote)
        await s.commit()
        return lote.id


async def _lote_con_huevos(client, cab, seeded_ids, ids, marca: str, cantidad: int = 1000) -> int:
    """Lote de planta con huevo fértil recibido: saldo para que la carga pase `BR-03`."""
    lote = await _lote_de_planta(f"DEC04-{marca}", seeded_ids)
    r = await client.post(OPS, headers=cab, json=_cuerpo(
        "egg_reception_hatchery", lote, farm_id=ids["farm_id"], house_id=ids["house_id"],
        egg_movements=[{"egg_type": "fertile", "quantity": cantidad}]))
    assert r.status_code == 201, r.text
    return lote


async def _carga(client, cab, lote: int, filas: list[dict], **extra):
    """Alta de una carga de incubación con las filas de `hatchery_params` indicadas."""
    return await client.post(OPS, headers=cab,
                             json=_cuerpo("incubation_load", lote, hatchery_params=filas, **extra))


async def _transferencia(client, cab, lote: int, filas: list[dict], **extra):
    """Alta de una transferencia a nacedora con las filas de `hatchery_params` indicadas."""
    return await client.post(OPS, headers=cab,
                             json=_cuerpo("transfer_to_hatcher", lote, hatchery_params=filas, **extra))


async def _eventos_del_lote(lote: int, tipo: EventType) -> int:
    async with database.async_session() as s:
        return (await s.execute(
            select(func.count()).select_from(OperationalEvent)
            .where(OperationalEvent.lot_id == lote, OperationalEvent.event_type == tipo)
        )).scalar_one()


async def _rechazo(r, mensaje: str | None, regla: str = REGLA) -> None:
    """El rechazo funcional: 400 con su regla y su mensaje, en español."""
    assert r.status_code == 400, r.text
    assert r.json()["rule"] == regla, r.json()
    if mensaje is not None:
        assert r.json()["detail"] == mensaje, r.json()


async def _planta_b(seeded_ids) -> int:
    """Una segunda planta de la **misma** empresa: la planta declarada no coincide con la máquina."""
    async with database.async_session() as s:
        otra = Hatchery(company_id=seeded_ids["company_id"],
                        name=f"DEC04 Planta B {uuid.uuid4().hex[:4]}",
                        code=f"DEC04-B-{uuid.uuid4().hex[:4]}", is_active=True)
        s.add(otra)
        await s.commit()
        return otra.id


async def _planta_nueva(seeded_ids, etiqueta: str) -> int:
    """Otra planta de la **misma** empresa del test, con nombre y código únicos.

    Es la planta que solo puede aparecer en la fila persistida si la derivación mira la tabla
    de máquinas que toca: ninguna otra planta del test la comparte.
    """
    async with database.async_session() as s:
        planta = Hatchery(company_id=seeded_ids["company_id"],
                          name=f"DEC04 Planta {etiqueta} {uuid.uuid4().hex[:4]}",
                          code=f"DEC04-{etiqueta}-{uuid.uuid4().hex[:4]}", is_active=True)
        s.add(planta)
        await s.commit()
        return planta.id


async def _maquina_con_id_propio(modelo, tabla_rival, planta: int,
                                 etiqueta: str) -> tuple[int, list[int]]:
    """Una máquina de la planta cuyo `id` **no existe** en la otra tabla de máquinas.

    Incubadoras y nacedoras viven en tablas distintas con secuencias propias: la primera
    nacedora que se crea puede caer en un id que ya es de una incubadora, y entonces una
    derivación que consultase la tabla equivocada acertaría por casualidad. Se crean máquinas
    de relleno hasta que una quede fuera del rango de la otra tabla —el bucle termina porque
    cada alta avanza la secuencia y los ids de la tabla rival están acotados—.

    Devuelve `(id, ids_creados)`: el relleno también se limpia al final de la prueba.
    """
    creadas: list[int] = []
    async with database.async_session() as s:
        while True:
            maquina = modelo(hatchery_id=planta, capacity=1000, is_active=True,
                             name=f"DEC04 {etiqueta} {uuid.uuid4().hex[:6]}")
            s.add(maquina)
            await s.flush()
            creadas.append(maquina.id)
            ocupado = (await s.execute(
                select(tabla_rival.id).where(tabla_rival.id == maquina.id))).first()
            if ocupado is None:
                await s.commit()
                return maquina.id, creadas


async def _borrar_lo_creado(eventos: list[int], nacedoras: list[int], incubadoras: list[int],
                            plantas: list[int]) -> None:
    """Retira lo que el caso creó, de hijos a padres (`FOREIGN KEY`).

    El resto del archivo deja sus filas en la base desechable; lo que se crea **a medida**
    para `DEC04-17` —planta, máquinas y el evento que las referencia— se borra para no dejar
    maestros nuevos al siguiente caso.
    """
    if not (eventos or nacedoras or incubadoras or plantas):
        return
    async with database.async_session() as s:
        if eventos:
            for tabla in ("operational_alerts", "hatchery_params"):
                await s.execute(text(f"DELETE FROM {tabla} WHERE event_id = ANY(:ids)"),
                                {"ids": eventos})
            await s.execute(text("DELETE FROM operational_events WHERE id = ANY(:ids)"),
                            {"ids": eventos})
        for tabla, ids in (("hatchers", nacedoras), ("incubators", incubadoras),
                           ("hatcheries", plantas)):
            if ids:
                await s.execute(text(f"DELETE FROM {tabla} WHERE id = ANY(:ids)"),
                                {"ids": list(ids)})
        await s.commit()


# ══════════════════════════════════════════════════════════════════════════════
#  Carga de incubación · `RR-37`
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_dec04_01_carga_sin_incubadora_es_400_rr37(client, auth_headers, seeded_ids):
    """`DEC04-01`: sin incubadora la carga no se registra, y no queda ninguna fila."""
    ids = await preparar(seeded_ids)
    lote = await _lote_con_huevos(client, auth_headers, seeded_ids, ids, "01")

    r = await _carga(client, auth_headers, lote, [{"quantity_loaded": 100}])
    await _rechazo(r, MENSAJE_CARGA)
    assert await _eventos_del_lote(lote, EventType.INCUBATION_LOAD) == 0, "un rechazo no escribe"


@pytest.mark.asyncio
async def test_dec04_02_carga_con_incubadora_valida_de_la_planta_es_201(client, auth_headers, seeded_ids):
    """`DEC04-02`: con la incubadora de la planta la carga se registra y la conserva."""
    ids = await preparar(seeded_ids)
    lote = await _lote_con_huevos(client, auth_headers, seeded_ids, ids, "02")

    r = await _carga(client, auth_headers, lote,
                     [{"incubator_id": ids["incubator_id"], "quantity_loaded": 100}])
    assert r.status_code == 201, r.text
    detalle = await _detalle(client, auth_headers, r.json()["id"])
    assert detalle["hatchery_params"][0]["incubator_id"] == ids["incubator_id"], detalle


@pytest.mark.asyncio
async def test_dec04_03_carga_con_nacedora_y_sin_incubadora_es_400_rr37(
        client, auth_headers, seeded_ids):
    """`DEC04-03`: `hatcher_id` no sustituye a la incubadora — son máquinas distintas."""
    ids = await preparar(seeded_ids)
    lote = await _lote_con_huevos(client, auth_headers, seeded_ids, ids, "03")

    r = await _carga(client, auth_headers, lote,
                     [{"hatcher_id": ids["hatcher_id"], "quantity_loaded": 100}])
    await _rechazo(r, MENSAJE_CARGA)
    assert await _eventos_del_lote(lote, EventType.INCUBATION_LOAD) == 0


@pytest.mark.asyncio
async def test_dec04_04_carga_con_incubadora_de_otra_planta_declarada_es_400_br07(
        client, auth_headers, seeded_ids):
    """`DEC04-04` · `SPEC 021 B5` (`BR-07`): la planta declarada manda y no coincide."""
    ids = await preparar(seeded_ids)
    lote = await _lote_con_huevos(client, auth_headers, seeded_ids, ids, "04")
    otra = await _planta_b(seeded_ids)

    r = await _carga(client, auth_headers, lote, [{
        "hatchery_id": otra, "incubator_id": ids["incubator_id"], "quantity_loaded": 100}])
    await _rechazo(r, "La incubadora no pertenece a la planta seleccionada", "BR-07")
    assert await _eventos_del_lote(lote, EventType.INCUBATION_LOAD) == 0


@pytest.mark.asyncio
async def test_dec04_05_carga_con_incubadora_inactiva_es_400_br07(client, auth_headers, seeded_ids):
    """`DEC04-05` · `BR-07` anterior, no debilitado: una máquina informada debe estar activa."""
    ids = await preparar(seeded_ids)
    lote = await _lote_con_huevos(client, auth_headers, seeded_ids, ids, "05")
    async with database.async_session() as s:
        inactiva = Incubator(hatchery_id=ids["hatchery_id"],
                             name=f"DEC04 Inactiva {uuid.uuid4().hex[:4]}", is_active=False)
        s.add(inactiva)
        await s.commit()
        inactiva_id = inactiva.id

    r = await _carga(client, auth_headers, lote,
                     [{"incubator_id": inactiva_id, "quantity_loaded": 100}])
    await _rechazo(r, "La incubadora seleccionada está inactiva", "BR-07")


@pytest.mark.asyncio
async def test_dec04_06_carga_con_incubadora_de_otra_empresa_se_rechaza_por_tenancy(
        client, auth_headers, seeded_ids):
    """`DEC04-06`: la máquina de otra empresa se comporta como inexistente (`BR-07`).

    El aislamiento de maestros por la empresa de su planta (`GA-UAT-BREEDER S2`) se evalúa
    antes que `RR-37`: la carga con una incubadora ajena no se guarda.
    """
    ids = await preparar(seeded_ids)
    lote = await _lote_con_huevos(client, auth_headers, seeded_ids, ids, "06")
    assert seeded_ids["company_id_2"], "la siembra de pruebas declara una segunda empresa"
    async with database.async_session() as s:
        planta_ajena = Hatchery(company_id=seeded_ids["company_id_2"],
                                name=f"DEC04 Ajena {uuid.uuid4().hex[:4]}",
                                code=f"DEC04-X-{uuid.uuid4().hex[:4]}", is_active=True)
        s.add(planta_ajena)
        await s.flush()
        ajena = Incubator(hatchery_id=planta_ajena.id,
                          name=f"DEC04 INC-AJENA {uuid.uuid4().hex[:4]}", is_active=True)
        s.add(ajena)
        await s.commit()
        ajena_id = ajena.id

    r = await _carga(client, auth_headers, lote,
                     [{"incubator_id": ajena_id, "quantity_loaded": 100}])
    await _rechazo(r, None, "BR-07")
    assert await _eventos_del_lote(lote, EventType.INCUBATION_LOAD) == 0


# ══════════════════════════════════════════════════════════════════════════════
#  Transferencia a nacedora · `RR-37`
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_dec04_07_transferencia_sin_nacedora_es_400_rr37(client, auth_headers, seeded_ids):
    """`DEC04-07`: sin nacedora la transferencia no se registra."""
    ids = await preparar(seeded_ids)
    lote = await _lote_de_planta("DEC04-07", seeded_ids)

    r = await _transferencia(client, auth_headers, lote, [{"quantity_transferred": 50}])
    await _rechazo(r, MENSAJE_TRANSFERENCIA)
    assert await _eventos_del_lote(lote, EventType.TRANSFER_TO_HATCHER) == 0


@pytest.mark.asyncio
async def test_dec04_08_transferencia_con_nacedora_valida_es_201(client, auth_headers, seeded_ids):
    """`DEC04-08`: con la nacedora de la planta la transferencia se registra."""
    ids = await preparar(seeded_ids)
    lote = await _lote_de_planta("DEC04-08", seeded_ids)

    r = await _transferencia(client, auth_headers, lote,
                             [{"hatcher_id": ids["hatcher_id"], "quantity_transferred": 50}])
    assert r.status_code == 201, r.text
    detalle = await _detalle(client, auth_headers, r.json()["id"])
    assert detalle["hatchery_params"][0]["hatcher_id"] == ids["hatcher_id"], detalle


@pytest.mark.asyncio
async def test_dec04_09_transferencia_con_incubadora_y_sin_nacedora_es_400_rr37(
        client, auth_headers, seeded_ids):
    """`DEC04-09`: `incubator_id` no sustituye a la nacedora."""
    ids = await preparar(seeded_ids)
    lote = await _lote_de_planta("DEC04-09", seeded_ids)

    r = await _transferencia(client, auth_headers, lote,
                             [{"incubator_id": ids["incubator_id"], "quantity_transferred": 50}])
    await _rechazo(r, MENSAJE_TRANSFERENCIA)
    assert await _eventos_del_lote(lote, EventType.TRANSFER_TO_HATCHER) == 0


# ══════════════════════════════════════════════════════════════════════════════
#  Planta derivada de la máquina · cantidad cero · otros eventos
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_dec04_10_la_planta_se_deriva_de_la_maquina_cuando_la_fila_la_omite(
        client, auth_headers, seeded_ids):
    """`DEC04-10`: la fila que informa la máquina y omite la planta la hereda para persistir.

    Sin máquina artificial ni planta «no identificada»: la planta es la de la máquina.
    """
    ids = await preparar(seeded_ids)
    lote = await _lote_con_huevos(client, auth_headers, seeded_ids, ids, "10")

    carga = await _carga(client, auth_headers, lote,
                         [{"incubator_id": ids["incubator_id"], "quantity_loaded": 100}])
    assert carga.status_code == 201, carga.text
    fila = (await _detalle(client, auth_headers, carga.json()["id"]))["hatchery_params"][0]
    assert (fila["hatchery_id"], fila["incubator_id"]) == (ids["hatchery_id"], ids["incubator_id"])

    transferencia = await _transferencia(client, auth_headers, lote,
                                         [{"hatcher_id": ids["hatcher_id"], "quantity_transferred": 20}])
    assert transferencia.status_code == 201, transferencia.text
    fila = (await _detalle(client, auth_headers, transferencia.json()["id"]))["hatchery_params"][0]
    assert (fila["hatchery_id"], fila["hatcher_id"]) == (ids["hatchery_id"], ids["hatcher_id"])

    declarada = await _carga(client, auth_headers, lote, [{
        "hatchery_id": ids["hatchery_id"], "incubator_id": ids["incubator_id"],
        "quantity_loaded": 50}])
    assert declarada.status_code == 201, declarada.text
    fila = (await _detalle(client, auth_headers, declarada.json()["id"]))["hatchery_params"][0]
    assert fila["hatchery_id"] == ids["hatchery_id"], "la planta declarada se conserva"


@pytest.mark.asyncio
async def test_dec04_11_cantidad_cero_sin_maquina_no_exime_de_la_maquina(
        client, auth_headers, seeded_ids):
    """`DEC04-11`: lo que obliga es la máquina de la operación, no la cantidad.

    Una fila en cero no cuenta como «fila con cantidad», pero el evento sigue exigiendo al
    menos una máquina del tipo correcto; y una fila **con** cantidad no puede quedarse sin ella.
    """
    ids = await preparar(seeded_ids)
    lote = await _lote_con_huevos(client, auth_headers, seeded_ids, ids, "11")

    solo_cero = await _carga(client, auth_headers, lote, [{"quantity_loaded": 0}])
    await _rechazo(solo_cero, MENSAJE_CARGA)
    assert await _eventos_del_lote(lote, EventType.INCUBATION_LOAD) == 0

    mixta = await _carga(client, auth_headers, lote, [
        {"incubator_id": ids["incubator_id"], "quantity_loaded": 100},
        {"quantity_loaded": 50}])
    await _rechazo(mixta, MENSAJE_CARGA)
    assert await _eventos_del_lote(lote, EventType.INCUBATION_LOAD) == 0

    cero_al_lado = await _carga(client, auth_headers, lote, [
        {"incubator_id": ids["incubator_id"], "quantity_loaded": 100},
        {"quantity_loaded": 0}])
    assert cero_al_lado.status_code == 201, cero_al_lado.text


@pytest.mark.asyncio
async def test_dec04_12_otros_eventos_siguen_sin_exigir_maquina(client, auth_headers, seeded_ids):
    """`DEC04-12`: la obligación es de la carga y de la transferencia, y de nadie más.

    `egg_reception_hatchery` y `ovoscopy` siguen registrándose sin máquina y sin `RR-37`.
    """
    ids = await preparar(seeded_ids)
    lote = await _lote_de_planta("DEC04-12", seeded_ids)
    ubicacion = {"farm_id": ids["farm_id"], "house_id": ids["house_id"]}

    recepcion = await client.post(OPS, headers=auth_headers, json=_cuerpo(
        "egg_reception_hatchery", lote,
        egg_movements=[{"egg_type": "fertile", "quantity": 100}], **ubicacion))
    assert recepcion.status_code == 201, recepcion.text

    ovoscopia = await client.post(OPS, headers=auth_headers, json=_cuerpo(
        "ovoscopy", lote, egg_movements=[{"egg_type": "fertile", "quantity": 10}]))
    assert ovoscopia.status_code == 201, ovoscopia.text
    assert REGLA not in ovoscopia.text, "RR-37 no es de este evento"


# ══════════════════════════════════════════════════════════════════════════════
#  No retroactivo — los históricos sin máquina siguen legibles y editables
# ══════════════════════════════════════════════════════════════════════════════

async def _carga_historica_sin_maquina(test_database_url, seeded_ids) -> int:
    """Una carga de incubación anterior a `RR-37`: su fila no declara máquina."""
    from app.operations.models import EventStatus

    return await _evento_historico(
        test_database_url, company_id=seeded_ids["company_id"], lot_id=seeded_ids["lot_id"],
        event_type=EventType.INCUBATION_LOAD, event_date=days_ago(7),
        status=EventStatus.REGISTERED, version=1, registered_by_id=seeded_ids["user_admin_id"])


@pytest.mark.asyncio
async def test_dec04_13_carga_historica_sin_maquina_se_lee_y_se_edita_en_observaciones(
        auth_headers, client, seeded_ids, test_database_url):
    """`DEC04-13`: editar **solo** las observaciones de una carga histórica no reevalúa `RR-37`."""
    event_id = await _carga_historica_sin_maquina(test_database_url, seeded_ids)
    assert (await _detalle(client, auth_headers, event_id))["hatchery_params"] == []

    r = await client.put(f"{OPS}/{event_id}", headers=auth_headers,
                         json={"observations": "Carga revisada en planta"})
    assert r.status_code == 200, r.text
    detalle = await _detalle(client, auth_headers, event_id)
    assert detalle["observations"] == "Carga revisada en planta"
    assert detalle["hatchery_params"] == [], "la carga histórica no se reescribe"


@pytest.mark.asyncio
async def test_dec04_14_transferencia_historica_sin_maquina_se_lee_y_se_edita_en_observaciones(
        auth_headers, client, seeded_ids, test_database_url):
    """`DEC04-14`: lo mismo para una transferencia histórica sin nacedora."""
    from app.operations.models import EventStatus

    event_id = await _evento_historico(
        test_database_url, company_id=seeded_ids["company_id"], lot_id=seeded_ids["lot_id"],
        event_type=EventType.TRANSFER_TO_HATCHER, event_date=days_ago(8),
        status=EventStatus.REGISTERED, version=1, registered_by_id=seeded_ids["user_admin_id"])
    r = await client.put(f"{OPS}/{event_id}", headers=auth_headers,
                         json={"observations": "Transferencia revisada en planta"})
    assert r.status_code == 200, r.text
    assert (await _detalle(client, auth_headers, event_id))["observations"] == (
        "Transferencia revisada en planta")


@pytest.mark.asyncio
async def test_dec04_15_la_edicion_no_transporta_hatchery_params_y_el_legado_sigue_editable(
        auth_headers, client, seeded_ids, test_database_url):
    """`DEC04-15`: `RR-37` no necesita guarda de edición — el contrato de edición no la alcanza.

    `OperationalEventUpdate` no admite `hatchery_params` (`extra="forbid"`): el `PUT` que
    intenta cambiarlos se rechaza con 422 y sin escribir nada (`test_p014_persistence`
    `test_ac09`). Por eso una carga histórica sin máquina sigue siendo editable en sus
    observaciones: la regla solo se exige en los registros nuevos.
    """
    event_id = await _carga_historica_sin_maquina(test_database_url, seeded_ids)

    r = await client.put(f"{OPS}/{event_id}", headers=auth_headers,
                         json={"hatchery_params": [{"quantity_loaded": 10}]})
    assert r.status_code == 422, r.text
    assert (await _detalle(client, auth_headers, event_id))["hatchery_params"] == []

    r = await client.put(f"{OPS}/{event_id}", headers=auth_headers,
                         json={"observations": "Carga legada revisada en planta"})
    assert r.status_code == 200, r.text
    detalle = await _detalle(client, auth_headers, event_id)
    assert detalle["observations"] == "Carga legada revisada en planta"
    assert detalle["hatchery_params"] == [], "la carga histórica no se reescribe"


# ══════════════════════════════════════════════════════════════════════════════
#  Orden de las reglas y planta derivada del **tipo** de máquina
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
@pytest.mark.parametrize("cantidad", [0, -5])
async def test_dec04_16_transferencia_sin_cantidad_y_sin_nacedora_responde_por_la_cantidad(
        client, auth_headers, seeded_ids, cantidad):
    """`DEC04-16`: sin cantidad, la transferencia responde por la cantidad (`HS1-B4`), no por `RR-37`.

    Orden de `validate_minimos_de_incubadora` en la rama `transfer_to_hatcher`: primero el dato
    sin el cual la fila no dice nada —cuántos huevos se transfieren, `HS1-B4`— y solo con la
    cantidad ya informada la máquina de la planta (`RR-37`). Quien registra una transferencia
    vacía recibe la petición del dato que falta antes que la de la nacedora: pedirle la máquina
    de una fila que no transfiere nada escondería la causa real del rechazo.

    Este es el único caso que distingue las dos ordenaciones: con cantidad positiva `HS1-B4` ya
    está superada y las dos ordenaciones dan `RR-37` (`DEC04-07`). La fila no declara nacedora
    a propósito —es la que `RR-37` reclamaría— para que el orden se note.

    Con `-5` la fila **no llega** a la regla: el contrato de entrada rechaza las cantidades
    negativas con `422` («las cantidades no pueden ser negativas»), igual que en
    `test_uat_hatchery_s1_validations.test_transferencia_necesita_cantidad_positiva`, que solo
    afirma «rechazado» (`400` o `422`). Se afirma el comportamiento real: en ninguno de los dos
    casos el rechazo habla de la nacedora.
    """
    lote = await _lote_de_planta("DEC04-16", seeded_ids)

    r = await _transferencia(client, auth_headers, lote, [{"quantity_transferred": cantidad}])
    if cantidad < 0:
        assert r.status_code == 422, r.text
        assert "no pueden ser negativas" in r.text, r.text
    else:
        await _rechazo(r, "Indique la cantidad de huevos transferidos (mayor que cero)", "HS1-B4")
    assert REGLA not in r.text, "el rechazo no habla de la nacedora"
    assert await _eventos_del_lote(lote, EventType.TRANSFER_TO_HATCHER) == 0, "un rechazo no escribe"


@pytest.mark.asyncio
async def test_dec04_16_carga_sin_cantidad_y_sin_incubadora_sigue_pidiendo_la_incubadora(
        client, auth_headers, seeded_ids):
    """`DEC04-16` (espejo en la carga): aquí gana `RR-37`, y la cantidad se reclama después.

    `validate_minimos_de_incubadora` no tiene rama de cantidad para la carga: la cantidad la
    valida `BR-03` en `validate_incubation_load`, que corre **después**. Una carga con
    `quantity_loaded: 0` y sin incubadora responde por tanto `RR-37`
    —comportamiento actual, afirmado aquí tal cual y coincidente con `DEC04-11`—; si algún día
    la carga estrena rama de cantidad, este caso lo dirá.
    """
    ids = await preparar(seeded_ids)
    lote = await _lote_con_huevos(client, auth_headers, seeded_ids, ids, "16")

    r = await _carga(client, auth_headers, lote, [{"quantity_loaded": 0}])
    await _rechazo(r, MENSAJE_CARGA)
    assert await _eventos_del_lote(lote, EventType.INCUBATION_LOAD) == 0, "un rechazo no escribe"


@pytest.mark.asyncio
async def test_dec04_17_la_planta_de_la_nacedora_se_deriva_de_la_tabla_de_nacedoras(
        client, auth_headers, seeded_ids):
    """`DEC04-17`: la planta se deriva de la tabla de **la máquina que la fila informa**.

    `_planta_de_la_maquina` busca el `hatcher_id` en `hatchers` y el `incubator_id` en
    `incubators`. La nacedora vive en una planta B distinta de la planta de la incubadora del
    test y su id no existe en `incubators`: una derivación que consultase la tabla equivocada
    —el `hatcher_id` leído como si fuera una incubadora— no encontraría planta y dejaría la
    fila sin `hatchery_id`, en vez de con la planta B.
    """
    lote = await _lote_de_planta("DEC04-17", seeded_ids)
    planta_b = await _planta_nueva(seeded_ids, "B")
    nacedora, relleno = await _maquina_con_id_propio(Hatcher, Incubator, planta_b, "NAC-B")
    evento = None
    try:
        r = await _transferencia(client, auth_headers, lote,
                                 [{"hatcher_id": nacedora, "quantity_transferred": 50}])
        assert r.status_code == 201, r.text
        evento = r.json()["id"]
        fila = (await _detalle(client, auth_headers, evento))["hatchery_params"][0]
        assert fila["hatchery_id"] == planta_b, fila
        assert fila["hatcher_id"] == nacedora, fila
    finally:
        await _borrar_lo_creado([evento] if evento else [], relleno, [], [planta_b])


@pytest.mark.asyncio
async def test_dec04_17_la_planta_de_la_incubadora_se_deriva_de_la_tabla_de_incubadoras(
        client, auth_headers, seeded_ids):
    """`DEC04-17` (espejo en la carga): la incubadora manda en su propia tabla.

    Incubadora en la planta C, con un id que no existe en `hatchers`, y la fila sin
    `hatchery_id`: la planta persistida es la C. Una derivación que buscase el `incubator_id`
    entre las nacedoras dejaría la planta en `NULL`.
    """
    ids = await preparar(seeded_ids)
    lote = await _lote_con_huevos(client, auth_headers, seeded_ids, ids, "17")
    planta_c = await _planta_nueva(seeded_ids, "C")
    incubadora, relleno = await _maquina_con_id_propio(Incubator, Hatcher, planta_c, "INC-C")
    evento = None
    try:
        r = await _carga(client, auth_headers, lote,
                         [{"incubator_id": incubadora, "quantity_loaded": 50}])
        assert r.status_code == 201, r.text
        evento = r.json()["id"]
        fila = (await _detalle(client, auth_headers, evento))["hatchery_params"][0]
        assert fila["hatchery_id"] == planta_c, fila
        assert fila["incubator_id"] == incubadora, fila
    finally:
        await _borrar_lo_creado([evento] if evento else [], [], relleno, [planta_c])
