"""UAT `GA-UAT-HATCHERY-S1` · bloque D — adjuntar un documento (HAT-S1-08, `SPEC 021` D1/D2)."""
import pathlib

import pytest
from sqlalchemy import func, select, text

from app import database
from app.operations import router as operations_router
from app.operations.models import Evidence
from tests.time_reference import iso_days_ago

PDF = b"%PDF-1.4\n%prueba\n"


async def _evento(client, cab) -> int:
    r = await client.post("/api/v1/operations", headers=cab, json={
        "lot_id": 2, "event_type": "weight_recording", "event_date": iso_days_ago(5),
        "bird_movements": [{"sex": "mixed", "quantity": 10, "avg_weight": 2000}]})
    assert r.status_code == 201, r.text
    return r.json()["id"]


async def _subir(client, cab, event_id, nombre="doc.pdf", contenido=PDF, mime="application/pdf"):
    return await client.post(f"/api/v1/operations/{event_id}/evidences", headers=cab,
                             files={"file": (nombre, contenido, mime)})


async def _total() -> int:
    async with database.async_session() as s:
        return (await s.execute(select(func.count()).select_from(Evidence))).scalar_one()


@pytest.mark.asyncio
async def test_un_pdf_se_adjunta_y_se_recupera(client, auth_headers, seeded_ids, monkeypatch, tmp_path):
    monkeypatch.setattr(operations_router, "MEDIA_DIR", str(tmp_path))
    evento = await _evento(client, auth_headers)
    r = await _subir(client, auth_headers, evento)
    assert r.status_code == 201, r.text
    bajada = await client.get(
        f"/api/v1/operations/{evento}/evidences/{r.json()['id']}/download", headers=auth_headers)
    assert bajada.status_code == 200, bajada.text
    assert bajada.content == PDF


@pytest.mark.asyncio
async def test_un_contenido_que_no_es_lo_que_declara_se_rechaza(
        client, auth_headers, seeded_ids, monkeypatch, tmp_path):
    monkeypatch.setattr(operations_router, "MEDIA_DIR", str(tmp_path))
    evento = await _evento(client, auth_headers)
    antes = await _total()
    r = await _subir(client, auth_headers, evento, contenido=b"<html>no soy un pdf</html>")
    assert r.status_code == 400, r.text
    assert await _total() == antes


@pytest.mark.asyncio
async def test_almacenamiento_no_disponible_responde_503_con_mensaje(
        client, auth_headers, seeded_ids, monkeypatch, tmp_path):
    ocupado = tmp_path / "no-es-directorio"
    ocupado.write_text("x")
    monkeypatch.setattr(operations_router, "MEDIA_DIR", str(ocupado))
    evento = await _evento(client, auth_headers)
    antes = await _total()
    r = await _subir(client, auth_headers, evento)
    assert r.status_code == 503, r.text
    assert "adjunto" in r.json()["detail"]
    assert await _total() == antes


@pytest.mark.asyncio
async def test_estado_no_editable_no_deja_fichero_huerfano(
        client, auth_headers, seeded_ids, monkeypatch, tmp_path):
    monkeypatch.setattr(operations_router, "MEDIA_DIR", str(tmp_path))
    evento = await _evento(client, auth_headers)
    async with database.async_session() as s:
        await s.execute(text(
            "UPDATE operational_events SET status = 'PENDING_REVIEW'::eventstatus WHERE id = :i"),
            {"i": evento})
        await s.commit()
    r = await _subir(client, auth_headers, evento)
    assert r.status_code == 400, r.text
    assert [p for p in tmp_path.rglob("*") if p.is_file()] == []


@pytest.mark.asyncio
async def test_un_nombre_de_archivo_muy_largo_no_falla(
        client, auth_headers, seeded_ids, monkeypatch, tmp_path):
    monkeypatch.setattr(operations_router, "MEDIA_DIR", str(tmp_path))
    evento = await _evento(client, auth_headers)
    r = await _subir(client, auth_headers, evento, nombre="á" * 300 + ".pdf")
    assert r.status_code == 201, r.text
    assert r.json()["file_name"].endswith(".pdf")


def test_la_imagen_crea_el_directorio_de_adjuntos_para_el_usuario_de_la_aplicacion():
    dockerfile = (pathlib.Path(__file__).resolve().parents[1] / "Dockerfile").read_text()
    previo = dockerfile.split("\nUSER avicola")[0]
    assert "mkdir -p /app/media/sap_exports" in previo
    assert "chown -R avicola:avicola /app/media" in previo


@pytest.mark.asyncio
async def test_un_riff_que_no_es_webp_se_rechaza_y_un_webp_se_admite(
        client, auth_headers, seeded_ids, monkeypatch, tmp_path):
    monkeypatch.setattr(operations_router, "MEDIA_DIR", str(tmp_path))
    evento = await _evento(client, auth_headers)
    r = await _subir(client, auth_headers, evento, nombre="audio.webp",
                     contenido=b"RIFF\x24\x00\x00\x00WAVEfmt ", mime="image/webp")
    assert r.status_code == 400, r.text
    r = await _subir(client, auth_headers, evento, nombre="foto.webp",
                     contenido=b"RIFF\x24\x00\x00\x00WEBPVP8 ", mime="image/webp")
    assert r.status_code == 201, r.text


@pytest.mark.asyncio
async def test_una_escritura_interrumpida_no_deja_fichero_a_medias(
        client, auth_headers, seeded_ids, monkeypatch, tmp_path):
    monkeypatch.setattr(operations_router, "MEDIA_DIR", str(tmp_path))
    evento = await _evento(client, auth_headers)
    antes = await _total()

    class _DiscoLleno:
        def __init__(self, ruta, modo):
            self.ruta = ruta

        async def __aenter__(self):
            pathlib.Path(self.ruta).write_bytes(b"%PD")
            return self

        async def __aexit__(self, *exc):
            return False

        async def write(self, _datos):
            raise OSError(28, "No space left on device")

    monkeypatch.setattr(operations_router.aiofiles, "open", _DiscoLleno)
    r = await _subir(client, auth_headers, evento)
    assert r.status_code == 503, r.text
    assert await _total() == antes
    assert [p for p in tmp_path.rglob("*") if p.is_file()] == []
