"""`B1` · `DEC-12` (inspección de transporte) y `DEC-09` (recolección de huevos).

Dos decisiones **ratificadas por la propietaria el 22-12-2026**
(`audit/ga-breeder-hatchery-owner-decisions-uat-recovery-04/RATIFICACION_PROPIETARIA.md`,
`FICHAS_CONSOLIDADAS_V2.md` §2 y `FASES_DE_IMPLEMENTACION.md` B1). Sin migración y sin cambio
de esquema: las reglas viven en las rutas de escritura, de modo que lo ya guardado se sigue
leyendo.

**`DEC-12` (`RP-S1-04`) — `RR-35`.** Un solo validador de la inspección de transporte para las
tres vías que la guardan: el evento `transport_inspection` (seis filas de `inspection_details`),
la salida de aves y el despacho de huevos (seis claves `transport_*` de `extra_data`). Al menos
UN parámetro de los seis —estado de jaulas, densidad, temperatura, ventilación, higiene y
duración— con un valor válido dentro de su rango; un formulario vacío no cuenta como
inspección. Ningún campo se hace obligatorio y `SPEC 015 D3` sigue en pie: la salida de aves se
registra sin inspección.

**`DEC-09` (`RP-S1-01`) — `RR-36`.** Una recolección de huevos sin ninguna cantidad informada
se rechaza. «Informada» es la fila que **declara** `quantity` (`EggMovementSchema.quantity`
tiene valor por omisión `0`, así que la ausencia y el cero explícito se distinguen por
`model_fields_set`). El cero explícito conserva su comportamiento actual: el estado «cero
conocido» como jornada sin producción no está ratificado, y tampoco se endurece a «al menos una
cantidad > 0».

Los datos de cada caso llevan el prefijo `DEC12-` / `DEC09-`.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.test_uat_s2_operations_pins import _alta_ubicacion
from tests.test_uat_s2_owner_decisions_a import _detalle, _evento_historico
from tests.time_reference import days_ago, iso_days_ago, recent_event_date

LOTE = 2
FARM = 1
HOUSE = 1

#: Las tres vías que hoy guardan una inspección de transporte (`DEC-12`).
VIAS = ("transport_inspection", "bird_exit", "egg_dispatch")

#: Los seis parámetros de `DEC-12`, con la forma en que cada vía los viaja: los numéricos van
#: como texto en `inspection_details.value` y como número en `extra_data["transport_*"]`; los
#: categóricos, como estado elegido.
NUMERICOS = ("density", "temperature", "duration_min")
CATEGORICOS = ("cage_condition", "ventilation", "hygiene")

MENSAJE_TRANSPORTE = (
    "Registre al menos un parámetro de la inspección de transporte con un valor válido "
    "(estado de jaulas, densidad, temperatura entre 0 y 50 °C, ventilación, higiene o duración)")
MENSAJE_RECOLECCION = "Registre la cantidad de al menos un tipo de huevo en la recolección"

REGLA_TRANSPORTE = "RR-35"
REGLA_RECOLECCION = "RR-36"


# ══════════════════════════════════════════════════════════════════════════════
#  Helpers
# ══════════════════════════════════════════════════════════════════════════════

def _filas_de_inspeccion(valores: dict) -> list[dict]:
    """La inspección como la manda el formulario de `transport_inspection`: una fila por parámetro.

    `None` deja el parámetro declarado y **sin valor**, que es el formulario vacío —las claves
    están, los datos no—.
    """
    filas = []
    for clave, valor in valores.items():
        fila: dict = {"parameter": clave}
        if clave in NUMERICOS:
            fila["value"] = None if valor is None else str(valor)
        else:
            fila["status"] = valor
        filas.append(fila)
    return filas


def _extra_de_inspeccion(valores: dict) -> dict:
    """La inspección como la mandan la salida de aves y el despacho de huevos: `extra_data`."""
    return {f"transport_{clave}": valor for clave, valor in valores.items()}


def _inspeccion_vacia() -> dict:
    """Los seis parámetros declarados con valor nulo: el formulario enviado en blanco."""
    return {clave: None for clave in (*CATEGORICOS, *NUMERICOS)}


async def _cuenta(url: str, sql: str, **params) -> int:
    motor = create_async_engine(url)
    try:
        async with motor.begin() as conexion:
            return int((await conexion.execute(text(sql), params)).scalar() or 0)
    finally:
        await motor.dispose()


async def _lote_nuevo(client, headers, marca: str, aves: int = 0) -> int:
    """Un lote nuevo de la marca del caso; con `aves`, una recepción que le da saldo."""
    r = await client.post("/api/v1/lots", headers=headers, json={
        "farm_id": FARM, "house_id": HOUSE,
        "lot_code": f"{marca}-{uuid.uuid4().hex[:8].upper()}",
        "bird_type": "breeder", "sex": "mixed", "start_date": iso_days_ago(21),
    })
    assert r.status_code == 201, r.text
    lote = r.json()["id"]
    if aves:
        recepcion = await client.post("/api/v1/operations", headers=headers, json={
            "lot_id": lote, "farm_id": FARM, "house_id": HOUSE,
            "event_type": "bird_reception", "event_date": recent_event_date(),
            "received_total": aves, "dead_on_arrival": 0, "rejected_on_arrival": 0,
            "bird_movements": [{"sex": "mixed", "quantity": aves}],
        })
        assert recepcion.status_code == 201, recepcion.text
    return lote


async def _lote_con_huevos(client, headers, marca: str, cantidad: int = 100) -> int:
    """Un lote nuevo con saldo de huevos fértiles para que el despacho pase `BR-02`."""
    lote = await _lote_nuevo(client, headers, marca)
    r = await client.post("/api/v1/operations", headers=headers, json={
        "lot_id": lote, "farm_id": FARM, "house_id": HOUSE,
        "event_type": "egg_collection", "event_date": recent_event_date(),
        "egg_movements": [{"egg_type": "fertile", "quantity": cantidad}],
    })
    assert r.status_code == 201, r.text
    return lote


async def _granja_destino(client, headers) -> int:
    """Una granja destino **propia** del caso, sin ninguna recepción (`RR-40` exige destino).

    No se usa ninguna granja sembrada —compartida con el resto de la suite—: un despacho
    hacia una granja ajena compite con los de otros archivos en el emparejamiento
    despacho↔recepción. Sin recepciones en un lote de esta granja no hay vínculo automático.
    """
    r = await client.post("/api/v1/masters/farms", headers=headers, json={
        "name": f"DEC12 Granja destino {uuid.uuid4().hex[:6].upper()}",
        "code": f"DEC12-DEST-{uuid.uuid4().hex[:8].upper()}",
    })
    assert r.status_code in (200, 201), r.text
    return r.json()["id"]


async def _alta_con_inspeccion(client, headers, via: str, valores: dict | None,
                               marca: str = "DEC12"):
    """Alta de una de las tres vías con la inspección indicada; `None` = **sin** inspección."""
    if via == "transport_inspection":
        extra = {} if valores is None else {"inspection_details": _filas_de_inspeccion(valores)}
        return await _alta_ubicacion(client, headers, via, **extra)
    if via == "bird_exit":
        lote = await _lote_nuevo(client, headers, marca, aves=50)
        cuerpo = {"lot_id": lote, "bird_movements": [{"sex": "mixed", "quantity": 5}]}
    else:  # egg_dispatch
        lote = await _lote_con_huevos(client, headers, marca)
        cuerpo = {"lot_id": lote, "egg_movements": [{"egg_type": "fertile", "quantity": 10}],
                  "destination_farm_id": await _granja_destino(client, headers)}
    if valores is not None:
        cuerpo["extra_data"] = _extra_de_inspeccion(valores)
    return await _alta_ubicacion(client, headers, via, **cuerpo)


# ══════════════════════════════════════════════════════════════════════════════
#  DEC-12 · `RR-35` — la inspección de transporte trae al menos un parámetro válido
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
@pytest.mark.parametrize("via", VIAS)
async def test_dec12_01_un_parametro_valido_es_201(auth_headers, client, via):
    """`DEC12-01`: un solo parámetro —numérico o categórico— ya acredita la inspección.

    El mismo validador para las tres vías; ningún campo es obligatorio por sí solo.
    """
    numerica = await _alta_con_inspeccion(client, auth_headers, via, {"temperature": 22})
    assert numerica.status_code == 201, (via, numerica.text)

    categorica = await _alta_con_inspeccion(client, auth_headers, via, {"hygiene": "good"})
    assert categorica.status_code == 201, (via, categorica.text)


@pytest.mark.asyncio
@pytest.mark.parametrize("via", VIAS)
async def test_dec12_02_formulario_vacio_es_rechazado(auth_headers, client, via):
    """`DEC12-02`: el formulario declarado y **en blanco** no cuenta como inspección."""
    r = await _alta_con_inspeccion(client, auth_headers, via, _inspeccion_vacia())
    assert r.status_code == 400, (via, r.text)
    assert r.json()["detail"] == MENSAJE_TRANSPORTE, (via, r.json())
    assert r.json()["rule"] == REGLA_TRANSPORTE, (via, r.json())


@pytest.mark.asyncio
@pytest.mark.parametrize("via", VIAS)
async def test_dec12_03_parametros_con_valores_vacios_es_rechazado(auth_headers, client, via):
    """`DEC12-03`: valores vacíos o solo espacios tampoco son un parámetro informado."""
    valores = {clave: ("   " if clave in CATEGORICOS else " ") for clave in (*CATEGORICOS, *NUMERICOS)}
    r = await _alta_con_inspeccion(client, auth_headers, via, valores)
    assert r.status_code == 400, (via, r.text)
    assert r.json()["detail"] == MENSAJE_TRANSPORTE, (via, r.json())
    assert r.json()["rule"] == REGLA_TRANSPORTE, (via, r.json())


@pytest.mark.asyncio
@pytest.mark.parametrize("via", VIAS)
@pytest.mark.parametrize("temperatura", [-1, 50.1, 90])
async def test_dec12_04_temperatura_fuera_de_rango_no_cuenta(auth_headers, client, via, temperatura):
    """`DEC12-04`: la temperatura debe caer entre 0 y 50 °C (rango ratificado).

    Fuera de rango no acredita la inspección: sin otro parámetro válido, se rechaza.
    """
    r = await _alta_con_inspeccion(client, auth_headers, via, {"temperature": temperatura})
    assert r.status_code == 400, (via, temperatura, r.text)
    assert r.json()["detail"] == MENSAJE_TRANSPORTE, (via, temperatura, r.json())
    assert r.json()["rule"] == REGLA_TRANSPORTE, (via, temperatura, r.json())


@pytest.mark.asyncio
@pytest.mark.parametrize("via", VIAS)
async def test_dec12_05_una_temperatura_fuera_de_rango_no_invalida_otro_parametro_valido(
        auth_headers, client, via):
    """`DEC12-05`: la regla es «al menos UN parámetro válido», no «todos válidos»."""
    r = await _alta_con_inspeccion(client, auth_headers, via,
                                   {"temperature": 90, "cage_condition": "good"})
    assert r.status_code == 201, (via, r.text)


@pytest.mark.asyncio
@pytest.mark.parametrize("via", VIAS)
async def test_dec12_06_numericos_absurdos_no_cuentan(auth_headers, client, via):
    """`DEC12-06`: densidad y duración admiten solo finitos, no negativos y dentro del techo."""
    for valores in ({"density": -1}, {"duration_min": -5}, {"density": 5000}, {"duration_min": 99999}):
        r = await _alta_con_inspeccion(client, auth_headers, via, valores)
        assert r.status_code == 400, (via, valores, r.text)
        assert r.json()["rule"] == REGLA_TRANSPORTE, (via, valores, r.json())


@pytest.mark.asyncio
@pytest.mark.parametrize("via", VIAS)
async def test_dec12_07_un_numerico_con_texto_no_es_una_medicion(auth_headers, client, via):
    """`DEC12-07`: «ok» no es una temperatura; el parámetro numérico exige una medición."""
    r = await _alta_con_inspeccion(client, auth_headers, via, {"temperature": "ok"})
    assert r.status_code == 400, (via, r.text)
    assert r.json()["rule"] == REGLA_TRANSPORTE, (via, r.json())


@pytest.mark.asyncio
async def test_dec12_08_el_evento_propio_sin_ninguna_fila_es_rechazado(auth_headers, client):
    """`DEC12-08`: el evento `transport_inspection` **es** la inspección; sin filas no dice nada."""
    r = await _alta_ubicacion(client, auth_headers, "transport_inspection")
    assert r.status_code == 400, r.text
    assert r.json()["detail"] == MENSAJE_TRANSPORTE, r.json()
    assert r.json()["rule"] == REGLA_TRANSPORTE, r.json()


@pytest.mark.asyncio
async def test_dec12_09_solo_el_nombre_del_parametro_no_es_inspeccion(auth_headers, client):
    """`DEC12-09`: las seis filas con su nombre y sin valor son el formulario vacío."""
    r = await _alta_ubicacion(client, auth_headers, "transport_inspection", inspection_details=[
        {"parameter": clave} for clave in (*CATEGORICOS, *NUMERICOS)])
    assert r.status_code == 400, r.text
    assert r.json()["rule"] == REGLA_TRANSPORTE, r.json()


@pytest.mark.asyncio
async def test_dec12_10_las_observaciones_no_sustituyen_a_los_parametros(auth_headers, client):
    """`DEC12-10`: en la inspección de transporte el contenido son los parámetros, no la nota."""
    r = await _alta_ubicacion(client, auth_headers, "transport_inspection",
                              observations="El vehículo llegó bien")
    assert r.status_code == 400, r.text
    assert r.json()["rule"] == REGLA_TRANSPORTE, r.json()


@pytest.mark.asyncio
@pytest.mark.parametrize("via", ("bird_exit", "egg_dispatch"))
async def test_dec12_11_sin_inspeccion_sigue_aceptada(auth_headers, client, via):
    """`DEC12-11` · `SPEC 015 D3`: el transporte es opcional en la salida y en el despacho.

    Sin inspección declarada no hay nada que validar: la operación se registra como hoy.
    """
    r = await _alta_con_inspeccion(client, auth_headers, via, None)
    assert r.status_code == 201, (via, r.text)


@pytest.mark.asyncio
async def test_dec12_12_salida_de_aves_y_despacho_sin_extra_data_siguen_aceptados(auth_headers, client):
    """`DEC12-12` · `SPEC 015 D3`: tampoco con un `extra_data` ajeno a la inspección."""
    lote = await _lote_nuevo(client, auth_headers, "DEC12", aves=50)
    r = await _alta_ubicacion(client, auth_headers, "bird_exit", lot_id=lote,
                              bird_movements=[{"sex": "mixed", "quantity": 5}],
                              extra_data={"transport_id_ref": "T-1"})
    assert r.status_code == 201, r.text


@pytest.mark.asyncio
async def test_dec12_13_editar_extra_data_no_deja_la_inspeccion_vacia(auth_headers, client):
    """`DEC12-13`: la edición del `extra_data` reevalúa el estado candidato (paridad con `RR-28`)."""
    lote = await _lote_nuevo(client, auth_headers, "DEC12", aves=50)
    alta = await _alta_ubicacion(client, auth_headers, "bird_exit", lot_id=lote,
                                 bird_movements=[{"sex": "mixed", "quantity": 5}],
                                 extra_data={"transport_temperature": 21})
    assert alta.status_code == 201, alta.text
    event_id = alta.json()["id"]

    vacia = await client.put(f"/api/v1/operations/{event_id}", headers=auth_headers,
                             json={"extra_data": {"transport_temperature": None}})
    assert vacia.status_code == 400, vacia.text
    assert vacia.json()["rule"] == REGLA_TRANSPORTE, vacia.json()
    assert (await _detalle(client, auth_headers, event_id))["extra_data"]["transport_temperature"] == 21

    valida = await client.put(f"/api/v1/operations/{event_id}", headers=auth_headers,
                              json={"extra_data": {"transport_duration_min": 45}})
    assert valida.status_code == 200, valida.text


@pytest.mark.asyncio
async def test_dec12_14_inspeccion_de_granja_sigue_con_su_regla(auth_headers, client):
    """`DEC12-14`: `RR-28` no cambia — su código y su mensaje siguen siendo los de la granja."""
    r = await _alta_ubicacion(client, auth_headers, "farm_inspection")
    assert r.status_code == 400, r.text
    assert r.json()["rule"] == "RR-28", r.json()
    assert r.json()["detail"] == (
        "Registre al menos un dato de la inspección: un valor, una observación o una evidencia"), r.json()


@pytest.mark.asyncio
async def test_dec12_15_inspeccion_historica_vacia_sigue_legible(
        auth_headers, client, seeded_ids, test_database_url):
    """`DEC12-15`: lo ya guardado no se toca — una inspección de transporte sin parámetros se lee."""
    from app.operations.models import EventStatus, EventType

    event_id = await _evento_historico(
        test_database_url, company_id=seeded_ids["company_id"], lot_id=LOTE, farm_id=FARM,
        house_id=HOUSE, event_type=EventType.TRANSPORT_INSPECTION, event_date=days_ago(7),
        status=EventStatus.REGISTERED, version=1, registered_by_id=seeded_ids["user_admin_id"])
    detalle = await _detalle(client, auth_headers, event_id)
    assert detalle["inspection_details"] == [] and not detalle["observations"]


@pytest.mark.asyncio
async def test_dec12_16_salida_historica_con_inspeccion_vacia_sigue_legible(
        auth_headers, client, seeded_ids, test_database_url):
    """`DEC12-16`: una salida de aves histórica con el formulario de inspección en blanco se lee."""
    from app.operations.models import EventStatus, EventType

    event_id = await _evento_historico(
        test_database_url, company_id=seeded_ids["company_id"], lot_id=LOTE, farm_id=FARM,
        house_id=HOUSE, event_type=EventType.BIRD_EXIT, event_date=days_ago(7),
        status=EventStatus.REGISTERED, version=1, registered_by_id=seeded_ids["user_admin_id"],
        extra_data={f"transport_{clave}": None for clave in (*CATEGORICOS, *NUMERICOS)})
    detalle = await _detalle(client, auth_headers, event_id)
    assert detalle["extra_data"]["transport_temperature"] is None


#: El formulario de inspección que las salidas y los despachos anteriores guardaron **en
#: blanco**: las seis claves `transport_*` declaradas y sin valor.
TRANSPORTE_EN_BLANCO = {f"transport_{clave}": None for clave in (*CATEGORICOS, *NUMERICOS)}


async def _historico_de_transporte(test_database_url, seeded_ids, tipo, extra_data: dict) -> int:
    """Una salida de aves o un despacho de huevos históricos, con su `extra_data` tal cual."""
    from app.operations.models import EventStatus

    return await _evento_historico(
        test_database_url, company_id=seeded_ids["company_id"], lot_id=LOTE, farm_id=FARM,
        house_id=HOUSE, event_type=tipo, event_date=days_ago(7),
        status=EventStatus.REGISTERED, version=1, registered_by_id=seeded_ids["user_admin_id"],
        extra_data=extra_data)


@pytest.mark.asyncio
async def test_dec12_17_editar_observaciones_de_salida_historica_no_bloquea(
        auth_headers, client, seeded_ids, test_database_url):
    """`DEC12-17`: editar **solo** las observaciones de una salida histórica no reevalúa `RR-35`.

    La salida antigua guardó las seis claves `transport_*` en blanco. La edición de las
    observaciones es ajena a la inspección de transporte: no se bloquea, y el `extra_data`
    queda como estaba.
    """
    from app.operations.models import EventType

    event_id = await _historico_de_transporte(
        test_database_url, seeded_ids, EventType.BIRD_EXIT, TRANSPORTE_EN_BLANCO)
    r = await client.put(f"/api/v1/operations/{event_id}", headers=auth_headers,
                         json={"observations": "Salida revisada en báscula"})
    assert r.status_code == 200, r.text
    detalle = await _detalle(client, auth_headers, event_id)
    assert detalle["observations"] == "Salida revisada en báscula"
    assert detalle["extra_data"]["transport_temperature"] is None, "la inspección no se toca"


@pytest.mark.asyncio
async def test_dec12_18_editar_observaciones_de_despacho_historico_no_bloquea(
        auth_headers, client, seeded_ids, test_database_url):
    """`DEC12-18`: lo mismo para el despacho de huevos histórico con el formulario en blanco."""
    from app.operations.models import EventType

    event_id = await _historico_de_transporte(
        test_database_url, seeded_ids, EventType.EGG_DISPATCH, TRANSPORTE_EN_BLANCO)
    r = await client.put(f"/api/v1/operations/{event_id}", headers=auth_headers,
                         json={"observations": "Despacho revisado en muelle"})
    assert r.status_code == 200, r.text
    detalle = await _detalle(client, auth_headers, event_id)
    assert detalle["observations"] == "Despacho revisado en muelle"
    assert detalle["extra_data"]["transport_temperature"] is None, "la inspección no se toca"


@pytest.mark.asyncio
async def test_dec12_19_editar_el_extra_data_no_deja_la_inspeccion_sin_parametros(
        auth_headers, client, seeded_ids, test_database_url):
    """`DEC12-19`: `RR-35` sí protege el `extra_data` de la salida.

    Cambiar el `extra_data` de una salida con inspección declarada para dejar los seis
    parámetros sin valor válido se rechaza, y el evento queda como estaba.
    """
    from app.operations.models import EventType

    event_id = await _historico_de_transporte(
        test_database_url, seeded_ids, EventType.BIRD_EXIT,
        {**TRANSPORTE_EN_BLANCO, "transport_temperature": 21})
    r = await client.put(f"/api/v1/operations/{event_id}", headers=auth_headers,
                         json={"extra_data": TRANSPORTE_EN_BLANCO})
    assert r.status_code == 400, r.text
    assert r.json()["detail"] == MENSAJE_TRANSPORTE, r.json()
    assert r.json()["rule"] == REGLA_TRANSPORTE, r.json()
    detalle = await _detalle(client, auth_headers, event_id)
    assert detalle["extra_data"]["transport_temperature"] == 21, "un rechazo no escribe"


@pytest.mark.asyncio
async def test_dec12_20_editar_el_extra_data_con_un_parametro_valido_es_200(
        auth_headers, client, seeded_ids, test_database_url):
    """`DEC12-20`: la otra cara — el `extra_data` que deja un parámetro válido entra."""
    from app.operations.models import EventType

    event_id = await _historico_de_transporte(
        test_database_url, seeded_ids, EventType.BIRD_EXIT, TRANSPORTE_EN_BLANCO)
    r = await client.put(f"/api/v1/operations/{event_id}", headers=auth_headers,
                         json={"extra_data": {**TRANSPORTE_EN_BLANCO, "transport_hygiene": "good"}})
    assert r.status_code == 200, r.text
    detalle = await _detalle(client, auth_headers, event_id)
    assert detalle["extra_data"]["transport_hygiene"] == "good"


# ══════════════════════════════════════════════════════════════════════════════
#  DEC-09 · `RR-36` — la recolección de huevos informa al menos una cantidad
# ══════════════════════════════════════════════════════════════════════════════

async def _recoleccion(client, headers, lote: int, filas: list[dict] | None):
    cuerpo: dict = {"lot_id": lote, "farm_id": FARM, "house_id": HOUSE,
                    "event_type": "egg_collection", "event_date": recent_event_date()}
    if filas is not None:
        cuerpo["egg_movements"] = filas
    return await client.post("/api/v1/operations", headers=headers, json=cuerpo)


@pytest.mark.asyncio
async def test_dec09_01_recoleccion_sin_ninguna_cantidad_es_rechazada(
        auth_headers, client, test_database_url):
    """`DEC09-01`: `UNKNOWN` —ningún tipo con cantidad informada— no se guarda, y nada persiste."""
    lote = await _lote_nuevo(client, auth_headers, "DEC09")
    eventos = "SELECT count(*) FROM operational_events WHERE lot_id = :lote"
    movimientos = ("SELECT count(*) FROM egg_movements em JOIN operational_events oe "
                   "ON oe.id = em.event_id WHERE oe.lot_id = :lote")

    sin_filas = await _recoleccion(client, auth_headers, lote, [])
    assert sin_filas.status_code == 400, sin_filas.text
    assert sin_filas.json()["detail"] == MENSAJE_RECOLECCION, sin_filas.json()
    assert sin_filas.json()["rule"] == REGLA_RECOLECCION, sin_filas.json()

    sin_cantidad = await _recoleccion(client, auth_headers, lote,
                                      [{"egg_type": "fertile"}, {"egg_type": "dirty"}])
    assert sin_cantidad.status_code == 400, sin_cantidad.text
    assert sin_cantidad.json()["detail"] == MENSAJE_RECOLECCION, sin_cantidad.json()
    assert sin_cantidad.json()["rule"] == REGLA_RECOLECCION, sin_cantidad.json()

    assert await _cuenta(test_database_url, eventos, lote=lote) == 0, "sin fila de evento"
    assert await _cuenta(test_database_url, movimientos, lote=lote) == 0, "sin filas de huevos"


@pytest.mark.asyncio
async def test_dec09_02_recoleccion_con_una_cantidad_positiva_es_201(auth_headers, client):
    """`DEC09-02`: con un tipo informado la recolección es válida, como hasta ahora."""
    lote = await _lote_nuevo(client, auth_headers, "DEC09")
    r = await _recoleccion(client, auth_headers, lote, [{"egg_type": "fertile", "quantity": 100}])
    assert r.status_code == 201, r.text
    detalle = await _detalle(client, auth_headers, r.json()["id"])
    assert [(f["egg_type"], f["quantity"]) for f in detalle["egg_movements"]] == [("fertile", 100)]


@pytest.mark.asyncio
async def test_dec09_03_cero_explicito_junto_a_otra_positiva_es_201(auth_headers, client):
    """`DEC09-03`: el cero declarado es un dato informado; junto a otro tipo, la recolección vale."""
    lote = await _lote_nuevo(client, auth_headers, "DEC09")
    r = await _recoleccion(client, auth_headers, lote, [
        {"egg_type": "fertile", "quantity": 100}, {"egg_type": "dirty", "quantity": 0}])
    assert r.status_code == 201, r.text
    detalle = await _detalle(client, auth_headers, r.json()["id"])
    assert [(f["egg_type"], f["quantity"]) for f in detalle["egg_movements"]] == [
        ("fertile", 100), ("dirty", 0)]


@pytest.mark.asyncio
async def test_dec09_04_cero_explicito_solo_conserva_su_comportamiento(auth_headers, client):
    """`DEC09-04`: no se endurece a «al menos una cantidad > 0» (alternativa B, no ratificada).

    El estado «cero conocido» como jornada sin producción **no** está ratificado: hoy la
    recolección con todas sus cantidades informadas en cero explícito se sigue aceptando igual
    que antes, sin marca nueva ni interpretación de cero conocido.
    """
    lote = await _lote_nuevo(client, auth_headers, "DEC09")
    r = await _recoleccion(client, auth_headers, lote, [{"egg_type": "fertile", "quantity": 0}])
    assert r.status_code == 201, r.text


@pytest.mark.asyncio
async def test_dec09_05_recoleccion_incompleta_no_se_rellena_con_ceros(auth_headers, client):
    """`DEC09-05`: un tipo sin dato no se convierte en cero ni se inventan filas.

    Lo que no se envió no existe: la recolección persiste **solo** las filas declaradas, sin
    filas nuevas para los demás tipos de huevo.
    """
    lote = await _lote_nuevo(client, auth_headers, "DEC09")
    r = await _recoleccion(client, auth_headers, lote, [
        {"egg_type": "fertile", "quantity": 100}, {"egg_type": "dirty"}])
    assert r.status_code == 201, r.text
    detalle = await _detalle(client, auth_headers, r.json()["id"])
    tipos = [f["egg_type"] for f in detalle["egg_movements"]]
    assert sorted(tipos) == ["dirty", "fertile"], tipos
    for ausente in ("broken", "infertile", "discarded", "commercial"):
        assert ausente not in tipos, f"no se inventa una fila para «{ausente}»"


@pytest.mark.asyncio
async def test_dec09_06_recoleccion_historica_vacia_sigue_legible(
        auth_headers, client, seeded_ids, test_database_url):
    """`DEC09-06`: las recolecciones vacías anteriores siguen leyéndose."""
    from app.operations.models import EventStatus, EventType

    event_id = await _evento_historico(
        test_database_url, company_id=seeded_ids["company_id"], lot_id=LOTE, farm_id=FARM,
        house_id=HOUSE, event_type=EventType.EGG_COLLECTION, event_date=days_ago(7),
        status=EventStatus.REGISTERED, version=1, registered_by_id=seeded_ids["user_admin_id"])
    assert (await _detalle(client, auth_headers, event_id))["egg_movements"] == []
