"""`GA-UAT-BREEDER` · hallazgo `RP-S1-05B` (ROJO → VERDE) · contrato del 422.

Cuando el cuerpo de la petición trae un literal no finito (`NaN`, `Infinity`,
`-Infinity`) en un campo numérico, pydantic lo rechaza y el error de validación
arrastra ese valor en su clave `input`. El manejador por defecto de FastAPI
serializa los errores con `jsonable_encoder` y `json.dumps(..., allow_nan=False)`,
que revienta con «Out of range float values are not JSON compliant»: el cliente
recibía **500** en lugar del **422** que la validación sin duda había decidido.

Estas pruebas fijan el contrato del manejador propio:

* una entrada no finita se rechaza con **422**, no con 500;
* la forma sigue siendo `{"detail": [ ... ]}` con `type`, `loc`, `msg`, `input` y
  `ctx` — la que lee `frontend/src/components/Toast.tsx`;
* el error de validación **normal** (`quantity: -5`) no se desfigura: mismo código
  y mismo `input` numérico.

La plantilla de datos es la de `test_uat_breeder_hatchery_s2_weights.py`, que se
reutiliza tal cual (prefijo `MQTW-`).
"""

from __future__ import annotations

import pytest

from tests.test_uat_breeder_hatchery_s2_weights import _token, esc  # noqa: F401
from tests.time_reference import recent_event_date

pytestmark = pytest.mark.asyncio


def _cuerpo_crudo(esc, fila: str) -> str:
    """Salida de aves con una fila de movimiento escrita a mano.

    Hace falta el cuerpo CRUDO porque `json.dumps` no emite `NaN`/`Infinity`: el
    parser de Python sí los acepta al leer.
    """
    return (
        '{"event_type": "bird_exit",'
        f' "event_date": "{recent_event_date()}",'
        f' "lot_id": {esc["lote"]}, "farm_id": {esc["granja"]}, "house_id": {esc["galpon"]},'
        f' "bird_movements": [{fila}]}}'
    )


async def _enviar_crudo(http_client, esc, cuerpo: str):
    cabeceras = {**_token(esc["operador"]), "content-type": "application/json"}
    return await http_client.post("/api/v1/operations", headers=cabeceras, content=cuerpo)


# ── (a) · entrada no finita en un campo entero → 422, no 500 ─────────────────────

async def test_cantidad_no_finita_devuelve_422_con_la_lista_de_errores(http_client, esc):
    """`quantity: NaN` es un error de validación corriente: 422, nunca 500."""
    cuerpo = _cuerpo_crudo(esc, '{"sex": "male", "quantity": NaN}')
    r = await _enviar_crudo(http_client, esc, cuerpo)

    assert r.status_code == 422, (
        f"Una cantidad NaN debía rechazarse con 422; respondió {r.status_code}: {r.text}")
    detalle = r.json()["detail"]
    assert isinstance(detalle, list) and detalle, (
        f"`detail` debe seguir siendo la lista de errores de FastAPI; fue {detalle!r}")
    for error in detalle:
        assert {"type", "loc", "msg"} <= set(error), (
            f"Cada error debe conservar type/loc/msg (los lee Toast.tsx); fue {error!r}")


# ── (b) · el error de validación NORMAL no cambia de forma ───────────────────────

async def test_cantidad_negativa_conserva_la_forma_habitual_del_422(http_client, esc):
    """Control: `quantity: -5` ya devolvía 422 y su `input` debe seguir siendo el número."""
    cuerpo = _cuerpo_crudo(esc, '{"sex": "male", "quantity": -5}')
    r = await _enviar_crudo(http_client, esc, cuerpo)

    assert r.status_code == 422, (
        f"Una cantidad negativa debía rechazarse con 422; respondió {r.status_code}: {r.text}")
    detalle = r.json()["detail"]
    assert isinstance(detalle, list) and detalle, (
        f"`detail` debe seguir siendo la lista de errores de FastAPI; fue {detalle!r}")

    entradas = [e.get("input") for e in detalle if "input" in e]
    assert -5 in entradas, (
        f"El `input` de un error normal no se toca: se esperaba el número -5; fue {entradas!r}")
    for error in detalle:
        assert {"type", "loc", "msg"} <= set(error), (
            f"Cada error debe conservar type/loc/msg (los lee Toast.tsx); fue {error!r}")


# ── (c) · entrada no finita en un campo decimal → 422, serializado como texto ────

async def test_peso_infinito_devuelve_422_y_el_input_se_serializa_como_texto(http_client, esc):
    """`avg_weight: Infinity` es rechazado y su `input` viaja como la cadena «inf»."""
    cuerpo = _cuerpo_crudo(esc, '{"sex": "male", "quantity": 10, "avg_weight": Infinity}')
    r = await _enviar_crudo(http_client, esc, cuerpo)

    assert r.status_code == 422, (
        f"Un peso infinito debía rechazarse con 422; respondió {r.status_code}: {r.text}")
    detalle = r.json()["detail"]
    assert isinstance(detalle, list) and detalle, (
        f"`detail` debe seguir siendo la lista de errores de FastAPI; fue {detalle!r}")

    entradas = [e.get("input") for e in detalle if "input" in e]
    assert any(isinstance(v, str) and "inf" in v.lower() for v in entradas), (
        f"El valor no finito debe sustituirse por su texto para poder serializarse; "
        f"se esperaba «inf» en `input`, fue {entradas!r}")
