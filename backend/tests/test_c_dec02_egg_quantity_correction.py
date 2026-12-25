"""`DEC-02` (fase 1) — corregir la **cantidad** de las filas de una recolección de huevos.

La corrección de submovimientos de aves ya escribe la fila (`bird_movements[<id>].quantity`).
`DEC-02` fase 1 extiende ese contrato a la **recolección de huevos**
(`egg_movements[<id>].quantity`): la fila se escribe, el evento queda en `corrected`, la versión
sube y el `CorrectionLog` guarda lo que había y lo que quedó.

Reglas que se recorren: solo `quantity` es corregible en una fila de huevos; **solo**
`egg_collection` admite esa corrección en esta fase (`RR-43`; `GA-REM-005`/`OD-19 §18` sigue
vigente para lo demás); el saldo fértil del lote (`BR-02`) no puede quedar negativo; el estado
aprobado sigue sin ser corregible; y el aislamiento (404 / 403) se conserva.
"""
from __future__ import annotations

import os
import uuid
from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.audit.models  # noqa: F401
import app.business_units.models  # noqa: F401
import app.corrections.models  # noqa: F401
import app.cutover.models  # noqa: F401
import app.lots.models  # noqa: F401
import app.operations.models  # noqa: F401
import app.review.models  # noqa: F401
from tests.environment_guard import TEST_DB_URL_ENV
from tests.owner_decisions_support import tipo_de_correccion
from tests.time_reference import iso_days_ago, recent_event_date

OPS = "/api/v1/operations"
CORR = "/api/v1/corrections"
#: `RR-43`: la cantidad de una fila de huevos solo se corrige en la recolección (fase 1).
FRAGMENTO_RR43 = "solo se admite en la recolección de huevos"

# ── Montaje ──────────────────────────────────────────────────────────────────

async def _lote(client, headers, seeded_ids) -> int:
    """Un lote nuevo por caso: el saldo de huevos se mide contra sus recolecciones."""
    r = await client.post("/api/v1/lots", headers=headers, json={
        "farm_id": seeded_ids["farm_id"], "house_id": seeded_ids["house_id"],
        "lot_code": f"DEC02-{uuid.uuid4().hex[:8].upper()}",
        "bird_type": "breeder", "sex": "mixed", "start_date": iso_days_ago(21),
    })
    assert r.status_code == 201, r.text
    return r.json()["id"]


async def _granja_destino(client, headers, seeded_ids) -> int:
    """Granja propia destino: el despacho a granja no exige transporte (`RR-41`)."""
    s = uuid.uuid4().hex[:6].upper()
    r = await client.post("/api/v1/masters/farms", headers=headers, json={
        "name": f"DEC02 destino {s}", "code": f"DEC02D-{s}",
        "company_id": seeded_ids["company_id"],
    })
    assert r.status_code == 201, r.text
    return r.json()["id"]


async def _recoleccion(client, headers, seeded_ids, lot_id, filas) -> dict:
    """Recolección de huevos por el alta real; `filas` = [(egg_type, quantity)]."""
    r = await client.post(OPS, headers=headers, json={
        "lot_id": lot_id, "farm_id": seeded_ids["farm_id"], "house_id": seeded_ids["house_id"],
        "event_type": "egg_collection", "event_date": recent_event_date(),
        "egg_movements": [{"egg_type": t, "quantity": q} for t, q in filas],
    })
    assert r.status_code == 201, r.text
    return r.json()


async def _despacho(client, headers, seeded_ids, lot_id, cantidad, destino) -> dict:
    """Despacho de huevo fértil a granja propia (`RR-40` satisfecha, `RR-41` no aplica)."""
    r = await client.post(OPS, headers=headers, json={
        "lot_id": lot_id, "farm_id": seeded_ids["farm_id"], "house_id": seeded_ids["house_id"],
        "event_type": "egg_dispatch", "event_date": recent_event_date(),
        "destination_farm_id": destino,
        "egg_movements": [{"egg_type": "fertile", "quantity": cantidad}],
    })
    assert r.status_code == 201, r.text
    return r.json()


async def _campos(client, headers, event_id) -> list[dict]:
    r = await client.get(f"{CORR}/events/{event_id}/correctable-fields", headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


async def _campo_de(client, headers, event_id, sufijo) -> dict:
    """La entrada del selector de la fila de huevos cuyo `field_name` termina en `sufijo`."""
    for campo in await _campos(client, headers, event_id):
        nombre = campo["field_name"]
        if nombre.startswith("egg_movements[") and nombre.endswith(sufijo):
            return campo
    raise AssertionError(
        f"el selector no ofrece una fila de huevos '{sufijo}': "
        f"{sorted(c['field_name'] for c in await _campos(client, headers, event_id))}"
    )


async def _corregir(client, headers, event_id, campo, valor, motivo="Error de digitación"):
    # `RR-27` (`OD-S2-01`): toda corrección declara su tipo.
    tipo = await tipo_de_correccion(client, headers)
    return await _corregir_con(client, headers, event_id, campo, valor, motivo, tipo)


async def _corregir_con(client, headers, event_id, campo, valor, motivo, tipo_id):
    cuerpo = {"event_id": event_id, "field_name": campo, "corrected_value": valor,
              "reason": motivo}
    if tipo_id is not None:
        cuerpo["correction_type_id"] = tipo_id
    return await client.post(CORR, headers=headers, json=cuerpo)


async def _detalle(client, headers, event_id) -> dict:
    r = await client.get(f"{OPS}/{event_id}", headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


async def _historial(client, headers, event_id) -> list[dict]:
    r = await client.get(f"{CORR}/event/{event_id}", headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


async def _fila_id(client, headers, event_id, egg_type="fertile") -> int:
    """Id de la fila `EggMovement` de ese tipo: lo que viaja en `egg_movements[<id>]`.

    El detalle del evento todavía no expone el `id` de sus filas de huevos (el esquema de
    lectura no lo declara), así que el id de montaje se lee de la base —mismo recurso que
    `_saldo`—. Si el contrato llegara a exponerlo, se prefiere el del detalle.
    """
    for fila in (await _detalle(client, headers, event_id))["egg_movements"]:
        if fila["egg_type"] == egg_type and fila.get("id") is not None:
            return fila["id"]

    motor = create_async_engine(os.environ[TEST_DB_URL_ENV])
    try:
        async with async_sessionmaker(motor)() as sesion:
            fila_id = (await sesion.execute(text(
                "SELECT id FROM egg_movements WHERE event_id = :e AND egg_type = :t "
                "ORDER BY id"), {"e": event_id, "t": egg_type})).scalars().first()
    finally:
        await motor.dispose()
    assert fila_id is not None, f"el evento {event_id} no tiene fila '{egg_type}'"
    return int(fila_id)


async def _cantidad(client, headers, event_id, egg_type) -> int:
    for fila in (await _detalle(client, headers, event_id))["egg_movements"]:
        if fila["egg_type"] == egg_type:
            return fila["quantity"]
    raise AssertionError(f"el evento {event_id} no tiene fila '{egg_type}'")


async def _saldo(url, lot_id) -> int:
    """`get_egg_balance` del lote, leído en una sesión propia (lo que ve el dominio)."""
    from app.operations.validators import get_egg_balance

    motor = create_async_engine(url)
    try:
        async with async_sessionmaker(motor)() as sesion:
            return await get_egg_balance(sesion, lot_id)
    finally:
        await motor.dispose()


async def _auditoria_de_correccion(url, event_id) -> int:
    """Entradas de auditoría de corrección del evento (`audit_correction`)."""
    motor = create_async_engine(url)
    try:
        async with async_sessionmaker(motor)() as sesion:
            return int((await sesion.execute(text(
                "SELECT count(*) FROM audit_logs WHERE entity_type = 'operational_event' "
                "AND entity_id = :e AND action::text ILIKE 'corrected' "
                "AND module::text ILIKE 'corrections'"), {"e": str(event_id)})).scalar() or 0)
    finally:
        await motor.dispose()


async def _forzar_estado(url, event_id, estado) -> None:
    """Lleva el evento a un estado que la API no produce en este punto (p. ej. `approved`)."""
    from app.operations.models import EventStatus, OperationalEvent

    motor = create_async_engine(url)
    try:
        async with async_sessionmaker(motor, expire_on_commit=False)() as sesion:
            evento = await sesion.get(OperationalEvent, event_id)
            assert evento is not None, event_id
            evento.status = EventStatus(estado)
            await sesion.commit()
    finally:
        await motor.dispose()


async def _recepcion_en_incubadora_por_orm(url, seeded_ids, lot_id, cantidad=50):
    """`egg_reception_hatchery` creada por ORM directo en la base.

    Montarla por API exige toda la cadena de despacho, planta incubadora y lote de
    incubadora; el caso solo necesita un evento de ese **tipo** con una fila de huevos para
    comprobar que `RR-43` lo rechaza, así que la fila se crea directamente.
    """
    from app.operations.models import EggMovement, EventStatus, EventType, OperationalEvent

    motor = create_async_engine(url)
    try:
        async with async_sessionmaker(motor, expire_on_commit=False)() as sesion:
            evento = OperationalEvent(
                company_id=seeded_ids["company_id"], lot_id=lot_id,
                event_type=EventType.EGG_RECEPTION_HATCHERY,
                event_date=date.fromisoformat(str(recent_event_date())),
                status=EventStatus.REGISTERED, version=1,
                registered_by_id=seeded_ids["user_admin_id"])
            sesion.add(evento)
            await sesion.flush()
            fila = EggMovement(event_id=evento.id, egg_type="fertile", quantity=cantidad)
            sesion.add(fila)
            await sesion.commit()
            return evento.id, fila.id
    finally:
        await motor.dispose()


async def _headers_de(client, username, password_env) -> dict:
    r = await client.post("/api/v1/login", json={
        "username": username, "password": os.environ[password_env]})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


async def _token_de_otra_empresa(client, headers, company_id) -> dict:
    """Token situado en la otra empresa (lo emite el super admin con `switch-company`)."""
    r = await client.post("/api/v1/switch-company", headers=headers,
                          json={"company_id": company_id})
    assert r.status_code == 200, r.text
    datos = r.json()
    token = datos.get("access_token") or datos.get("token")
    assert token, f"switch-company no devolvió un token: {datos}"
    return {"Authorization": f"Bearer {token}"}


# ── 01 · la fila fértil se corrige y deja traza ───────────────────────────────

@pytest.mark.asyncio
async def test_dec02_01_corregir_fertil_guarda_original_nuevo_estado_y_version(
        auth_headers, client, seeded_ids):
    lote = await _lote(client, auth_headers, seeded_ids)
    evento = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    antes = await _detalle(client, auth_headers, evento["id"])
    fila = await _campo_de(client, auth_headers, evento["id"], ".quantity")

    r = await _corregir(client, auth_headers, evento["id"], fila["field_name"], "80")
    assert r.status_code == 201, r.text
    creada = r.json()
    assert creada["field_name"] == fila["field_name"], creada
    assert str(creada["original_value"]) == "100", creada
    assert str(creada["corrected_value"]) == "80", creada

    despues = await _detalle(client, auth_headers, evento["id"])
    assert despues["status"] == "corrected", despues
    assert despues["version"] == antes["version"] + 1, (antes["version"], despues["version"])
    assert await _cantidad(client, auth_headers, evento["id"], "fertile") == 80, (
        "la corrección escribe el valor en la fila de huevos, no solo en el registro")


# ── 02 · sin tipo de corrección no hay corrección (`RR-27`) ───────────────────

@pytest.mark.asyncio
async def test_dec02_02_sin_tipo_de_correccion_es_400_y_nada_cambia(
        auth_headers, client, seeded_ids):
    lote = await _lote(client, auth_headers, seeded_ids)
    evento = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    fila = await _campo_de(client, auth_headers, evento["id"], ".quantity")

    r = await _corregir_con(client, auth_headers, evento["id"], fila["field_name"], "80",
                            "Error de digitación", None)
    assert r.status_code == 400, r.text
    assert "Seleccione el tipo de corrección" in r.json()["detail"], r.text

    assert (await _detalle(client, auth_headers, evento["id"]))["status"] == "registered"
    assert await _cantidad(client, auth_headers, evento["id"], "fertile") == 100
    assert await _historial(client, auth_headers, evento["id"]) == []


# ── 03 · el motivo es obligatorio ─────────────────────────────────────────────

@pytest.mark.asyncio
async def test_dec02_03_motivo_vacio_se_rechaza_y_nada_cambia(auth_headers, client, seeded_ids):
    lote = await _lote(client, auth_headers, seeded_ids)
    evento = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    fila = await _campo_de(client, auth_headers, evento["id"], ".quantity")
    tipo = await tipo_de_correccion(client, auth_headers)

    for motivo in ("", "   ", "abc"):
        r = await _corregir_con(client, auth_headers, evento["id"], fila["field_name"], "80",
                                motivo, tipo)
        assert r.status_code in (400, 422), (motivo, r.status_code, r.text)

    assert (await _detalle(client, auth_headers, evento["id"]))["status"] == "registered"
    assert await _cantidad(client, auth_headers, evento["id"], "fertile") == 100
    assert await _historial(client, auth_headers, evento["id"]) == []


# ── 04 · el saldo de huevos se recalcula ──────────────────────────────────────

@pytest.mark.asyncio
async def test_dec02_04_el_saldo_recalcula_de_100_a_80(
        auth_headers, client, seeded_ids, test_database_url):
    lote = await _lote(client, auth_headers, seeded_ids)
    evento = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    assert await _saldo(test_database_url, lote) == 100

    fila = await _campo_de(client, auth_headers, evento["id"], ".quantity")
    r = await _corregir(client, auth_headers, evento["id"], fila["field_name"], "80")
    assert r.status_code == 201, r.text
    assert await _saldo(test_database_url, lote) == 80


# ── 05 · `BR-02`: bajar la fila fértil por debajo de lo despachado ────────────

@pytest.mark.asyncio
async def test_dec02_05_bajar_fertil_bajo_lo_despachado_es_br02_y_fila_intacta(
        auth_headers, client, seeded_ids, test_database_url):
    lote = await _lote(client, auth_headers, seeded_ids)
    evento = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    await _despacho(client, auth_headers, seeded_ids, lote, 90,
                    await _granja_destino(client, auth_headers, seeded_ids))
    assert await _saldo(test_database_url, lote) == 10

    fila = await _campo_de(client, auth_headers, evento["id"], ".quantity")
    r = await _corregir(client, auth_headers, evento["id"], fila["field_name"], "80")
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "BR-02", r.text
    assert await _cantidad(client, auth_headers, evento["id"], "fertile") == 100
    assert (await _detalle(client, auth_headers, evento["id"]))["status"] == "registered"
    assert await _historial(client, auth_headers, evento["id"]) == []
    assert await _saldo(test_database_url, lote) == 10


# ── 06 · subir siempre se admite; bajar hasta el saldo exacto también ────────

@pytest.mark.asyncio
async def test_dec02_06_subir_aceptado_y_bajar_hasta_saldo_cero_aceptado(
        auth_headers, client, seeded_ids, test_database_url):
    destino = await _granja_destino(client, auth_headers, seeded_ids)

    # (a) despacho de 90 sobre una recolección de 100: subir a 150 deja saldo 60 y se acepta.
    lote_a = await _lote(client, auth_headers, seeded_ids)
    evento_a = await _recoleccion(client, auth_headers, seeded_ids, lote_a, [("fertile", 100)])
    await _despacho(client, auth_headers, seeded_ids, lote_a, 90, destino)
    fila_a = await _campo_de(client, auth_headers, evento_a["id"], ".quantity")
    r = await _corregir(client, auth_headers, evento_a["id"], fila_a["field_name"], "150")
    assert r.status_code == 201, r.text
    assert await _cantidad(client, auth_headers, evento_a["id"], "fertile") == 150
    assert await _saldo(test_database_url, lote_a) == 60

    # (b) bajar hasta el saldo exactamente cero (100 − 90 = 10 → la fila baja a 90) se acepta.
    lote_b = await _lote(client, auth_headers, seeded_ids)
    evento_b = await _recoleccion(client, auth_headers, seeded_ids, lote_b, [("fertile", 100)])
    await _despacho(client, auth_headers, seeded_ids, lote_b, 90, destino)
    fila_b = await _campo_de(client, auth_headers, evento_b["id"], ".quantity")
    r = await _corregir(client, auth_headers, evento_b["id"], fila_b["field_name"], "90")
    assert r.status_code == 201, r.text
    assert await _cantidad(client, auth_headers, evento_b["id"], "fertile") == 90
    assert await _saldo(test_database_url, lote_b) == 0


# ── 07 · las filas no fértiles no se bloquean por saldo ───────────────────────

@pytest.mark.asyncio
async def test_dec02_07_bajar_dirty_de_50_a_0_con_saldo_fertil_cero_se_permite(
        auth_headers, client, seeded_ids, test_database_url):
    lote = await _lote(client, auth_headers, seeded_ids)
    evento = await _recoleccion(client, auth_headers, seeded_ids, lote, [("dirty", 50)])
    assert await _saldo(test_database_url, lote) == 0

    fila = await _campo_de(client, auth_headers, evento["id"], ".quantity")
    r = await _corregir(client, auth_headers, evento["id"], fila["field_name"], "0")
    assert r.status_code == 201, r.text
    assert await _cantidad(client, auth_headers, evento["id"], "dirty") == 0


# ── 08 · `RR-43`: un despacho de huevos no corrige su cantidad ────────────────

@pytest.mark.asyncio
async def test_dec02_08_egg_dispatch_se_rechaza_con_rr43_y_queda_intacto(
        auth_headers, client, seeded_ids):
    lote = await _lote(client, auth_headers, seeded_ids)
    await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    despacho = await _despacho(client, auth_headers, seeded_ids, lote, 90,
                               await _granja_destino(client, auth_headers, seeded_ids))
    fila_id = await _fila_id(client, auth_headers, despacho["id"])

    r = await _corregir(client, auth_headers, despacho["id"],
                        f"egg_movements[{fila_id}].quantity", "50")
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "RR-43", r.text
    assert FRAGMENTO_RR43 in r.json()["detail"], r.text

    assert await _cantidad(client, auth_headers, despacho["id"], "fertile") == 90
    assert (await _detalle(client, auth_headers, despacho["id"]))["status"] == "registered"
    assert await _historial(client, auth_headers, despacho["id"]) == []


# ── 09 · `RR-43`: la recepción en incubadora tampoco ──────────────────────────

@pytest.mark.asyncio
async def test_dec02_09_egg_reception_hatchery_se_rechaza_con_rr43(
        auth_headers, client, seeded_ids, test_database_url):
    lote = await _lote(client, auth_headers, seeded_ids)
    event_id, fila_id = await _recepcion_en_incubadora_por_orm(test_database_url, seeded_ids, lote)

    r = await _corregir(client, auth_headers, event_id,
                        f"egg_movements[{fila_id}].quantity", "20")
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "RR-43", r.text
    assert FRAGMENTO_RR43 in r.json()["detail"], r.text
    assert await _cantidad(client, auth_headers, event_id, "fertile") == 50
    assert (await _detalle(client, auth_headers, event_id))["status"] == "registered"


# ── 10 · un evento aprobado no es corregible ──────────────────────────────────

@pytest.mark.asyncio
async def test_dec02_10_evento_aprobado_se_rechaza_por_estado(
        auth_headers, client, seeded_ids, test_database_url):
    lote = await _lote(client, auth_headers, seeded_ids)
    evento = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    fila_id = await _fila_id(client, auth_headers, evento["id"])
    await _forzar_estado(test_database_url, evento["id"], "approved")

    r = await _corregir(client, auth_headers, evento["id"],
                        f"egg_movements[{fila_id}].quantity", "80")
    assert r.status_code == 400, r.text
    assert "El evento no se puede corregir en estado 'Aprobado'" in r.json()["detail"], r.text
    assert await _cantidad(client, auth_headers, evento["id"], "fertile") == 100
    assert await _historial(client, auth_headers, evento["id"]) == []


# ── 11 · en una fila de huevos solo se corrige `quantity` ─────────────────────

@pytest.mark.asyncio
async def test_dec02_11_egg_type_no_es_corregible(auth_headers, client, seeded_ids):
    lote = await _lote(client, auth_headers, seeded_ids)
    evento = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    fila_id = await _fila_id(client, auth_headers, evento["id"])

    r = await _corregir(client, auth_headers, evento["id"],
                        f"egg_movements[{fila_id}].egg_type", "dirty")
    assert r.status_code == 400, r.text
    assert "no es corregible" in r.json()["detail"], r.text
    assert await _cantidad(client, auth_headers, evento["id"], "fertile") == 100


# ── 12 · fila de otro evento ──────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_dec02_12_fila_de_otro_evento_es_400(auth_headers, client, seeded_ids):
    lote = await _lote(client, auth_headers, seeded_ids)
    otro = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 30)])
    evento = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    fila_ajena = await _fila_id(client, auth_headers, otro["id"])

    r = await _corregir(client, auth_headers, evento["id"],
                        f"egg_movements[{fila_ajena}].quantity", "80")
    assert r.status_code == 400, r.text
    assert "no es corregible" in r.json()["detail"], r.text
    assert await _cantidad(client, auth_headers, evento["id"], "fertile") == 100
    assert await _cantidad(client, auth_headers, otro["id"], "fertile") == 30


# ── 13 · valores imposibles ───────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_dec02_13_valores_invalidos_400_y_cero_explicito_aceptado(
        auth_headers, client, seeded_ids):
    lote = await _lote(client, auth_headers, seeded_ids)
    evento = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    campo = f"egg_movements[{await _fila_id(client, auth_headers, evento['id'])}].quantity"

    for valor in ("abc", "-1", "", "1.5"):
        r = await _corregir(client, auth_headers, evento["id"], campo, valor)
        assert r.status_code == 400, (valor, r.status_code, r.text)
        detalle = r.json()["detail"]
        assert isinstance(detalle, str) and detalle, r.text
        assert await _cantidad(client, auth_headers, evento["id"], "fertile") == 100

    cero = await _corregir(client, auth_headers, evento["id"], campo, "0")
    assert cero.status_code == 201, cero.text
    assert await _cantidad(client, auth_headers, evento["id"], "fertile") == 0


# ── 14 · aislamiento entre empresas ───────────────────────────────────────────

@pytest.mark.asyncio
async def test_dec02_14_otra_empresa_recibe_404(auth_headers, client, seeded_ids):
    lote = await _lote(client, auth_headers, seeded_ids)
    evento = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    fila_id = await _fila_id(client, auth_headers, evento["id"])
    ajenos = await _token_de_otra_empresa(client, auth_headers, seeded_ids["company_id_2"])

    r = await _corregir(client, ajenos, evento["id"], f"egg_movements[{fila_id}].quantity", "80")
    assert r.status_code == 404, r.text
    assert await _cantidad(client, auth_headers, evento["id"], "fertile") == 100


# ── 15 · sin permiso de corrección ────────────────────────────────────────────

@pytest.mark.asyncio
async def test_dec02_15_sin_permiso_de_correccion_es_403(auth_headers, client, seeded_ids):
    from seeds.test_seeds import TEST_OPERATOR_PASSWORD_ENV, TEST_OPERATOR_USERNAME

    lote = await _lote(client, auth_headers, seeded_ids)
    evento = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    operador = await _headers_de(client, TEST_OPERATOR_USERNAME, TEST_OPERATOR_PASSWORD_ENV)
    fila_id = await _fila_id(client, auth_headers, evento["id"])

    r = await _corregir(client, operador, evento["id"],
                        f"egg_movements[{fila_id}].quantity", "80")
    assert r.status_code == 403, r.text
    assert await _cantidad(client, auth_headers, evento["id"], "fertile") == 100


# ── 16 · el selector: filas de la recolección sí, del despacho no ─────────────

@pytest.mark.asyncio
async def test_dec02_16_correctable_fields_lista_filas_de_recoleccion_y_no_de_despacho(
        auth_headers, client, seeded_ids):
    lote = await _lote(client, auth_headers, seeded_ids)
    evento = await _recoleccion(client, auth_headers, seeded_ids, lote,
                                [("fertile", 100), ("dirty", 20)])
    campos = await _campos(client, auth_headers, evento["id"])
    de_huevos = [c for c in campos if c["field_name"].startswith("egg_movements[")]

    esperadas = {}
    for f in (await _detalle(client, auth_headers, evento["id"]))["egg_movements"]:
        fila_id = await _fila_id(client, auth_headers, evento["id"], f["egg_type"])
        esperadas[f"egg_movements[{fila_id}].quantity"] = f["egg_type"]
    assert len(de_huevos) == len(esperadas), sorted(c["field_name"] for c in de_huevos)
    for campo in de_huevos:
        assert campo["field_name"] in esperadas, campo
        assert campo["row_id"] is not None, campo
        assert campo["row_label"] == esperadas[campo["field_name"]], campo
        assert campo["value_type"] == "integer", campo
        assert campo["label_key"] == "corrections.fields.egg_movements.quantity", campo

    despacho = await _despacho(client, auth_headers, seeded_ids, lote, 50,
                               await _granja_destino(client, auth_headers, seeded_ids))
    nombres = [c["field_name"] for c in await _campos(client, auth_headers, despacho["id"])]
    assert not any(n.startswith("egg_movements[") for n in nombres), nombres


# ── 17 · el evento conserva lo suyo y el historial queda listado ──────────────

@pytest.mark.asyncio
async def test_dec02_17_el_evento_conserva_sus_campos_y_el_log_queda_listado(
        auth_headers, client, seeded_ids):
    lote = await _lote(client, auth_headers, seeded_ids)
    evento = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    antes = await _detalle(client, auth_headers, evento["id"])
    motivo = "Recolección mal digitada"

    r = await _corregir(client, auth_headers, evento["id"],
                        f"egg_movements[{await _fila_id(client, auth_headers, evento['id'])}].quantity",
                        "80", motivo)
    assert r.status_code == 201, r.text

    despues = await _detalle(client, auth_headers, evento["id"])
    for campo in ("event_date", "lot_id", "event_type", "registered_by_id"):
        assert despues[campo] == antes[campo], (campo, antes[campo], despues[campo])

    historial = await _historial(client, auth_headers, evento["id"])
    entradas = [c for c in historial if c["field_name"].startswith("egg_movements[")]
    assert len(entradas) == 1, historial
    assert str(entradas[0]["original_value"]) == "100", entradas[0]
    assert str(entradas[0]["corrected_value"]) == "80", entradas[0]
    assert entradas[0]["reason"] == motivo, entradas[0]
    assert entradas[0]["corrected_by_id"] is not None, entradas[0]


# ── 18 · la corrección se audita ──────────────────────────────────────────────

@pytest.mark.asyncio
async def test_dec02_18_la_correccion_deja_entrada_de_auditoria(
        auth_headers, client, seeded_ids, test_database_url):
    lote = await _lote(client, auth_headers, seeded_ids)
    evento = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    assert await _auditoria_de_correccion(test_database_url, evento["id"]) == 0

    r = await _corregir(client, auth_headers, evento["id"],
                        f"egg_movements[{await _fila_id(client, auth_headers, evento['id'])}].quantity", "80")
    assert r.status_code == 201, r.text
    assert await _auditoria_de_correccion(test_database_url, evento["id"]) >= 1



# ── 19 · el mensaje «Campos admitidos: …» no ofrece filas de huevos fuera de la recolección ──

@pytest.mark.asyncio
async def test_dec02_19_el_mensaje_de_campos_admitidos_de_un_despacho_no_ofrece_filas_de_huevos(
        auth_headers, client, seeded_ids):
    lote = await _lote(client, auth_headers, seeded_ids)
    await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    despacho = await _despacho(client, auth_headers, seeded_ids, lote, 90,
                               await _granja_destino(client, auth_headers, seeded_ids))

    # El mensaje que enumera las filas admitidas es el de un submovimiento no corregible. El
    # campo inexistente viaja en una fila de aves que no existe: así lo que se lee en
    # «Campos admitidos: …» es solo la enumeración, sin el nombre pedido en el prefijo.
    inexistente = "bird_movements[0].campo_inexistente"

    r = await _corregir(client, auth_headers, despacho["id"], inexistente, "x")
    assert r.status_code == 400, r.text
    assert "no es corregible" in r.json()["detail"], r.text
    assert "Campos admitidos" in r.json()["detail"], r.text
    assert "egg_movements[" not in r.json()["detail"], r.text

    # Gemelo: en una recolección de huevos el mismo mensaje sí enumera sus filas de huevos.
    recoleccion = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 30)])
    fila = await _fila_id(client, auth_headers, recoleccion["id"])
    r = await _corregir(client, auth_headers, recoleccion["id"], inexistente, "x")
    assert r.status_code == 400, r.text
    assert "no es corregible" in r.json()["detail"], r.text
    assert f"egg_movements[{fila}].quantity" in r.json()["detail"], r.text


# ── 20 · `RR-43` se evalúa por el tipo de evento, no por la existencia de la fila ──

@pytest.mark.asyncio
async def test_dec02_20_rr43_no_depende_de_que_la_fila_exista(auth_headers, client, seeded_ids):
    lote = await _lote(client, auth_headers, seeded_ids)
    await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 100)])
    despacho = await _despacho(client, auth_headers, seeded_ids, lote, 90,
                               await _granja_destino(client, auth_headers, seeded_ids))
    inexistente = "egg_movements[999999].quantity"

    # En el despacho la fila no existe y `RR-43` se levanta igual: la regla depende del tipo de
    # evento y se evalúa antes de buscar la fila (no se degrada a «no es corregible»).
    r = await _corregir(client, auth_headers, despacho["id"], inexistente, "5")
    assert r.status_code == 400, r.text
    assert r.json().get("rule") == "RR-43", r.text
    assert FRAGMENTO_RR43 in r.json()["detail"], r.text
    assert await _cantidad(client, auth_headers, despacho["id"], "fertile") == 90
    assert await _historial(client, auth_headers, despacho["id"]) == []

    # En la recolección, donde `RR-43` no aplica, el mismo id inexistente sí es «no es
    # corregible»: primero el tipo de evento, después la fila y el campo.
    recoleccion = await _recoleccion(client, auth_headers, seeded_ids, lote, [("fertile", 30)])
    r = await _corregir(client, auth_headers, recoleccion["id"], inexistente, "5")
    assert r.status_code == 400, r.text
    assert r.json().get("rule") != "RR-43", r.text
    assert "no es corregible" in r.json()["detail"], r.text
    assert await _cantidad(client, auth_headers, recoleccion["id"], "fertile") == 30
    assert await _historial(client, auth_headers, recoleccion["id"]) == []
