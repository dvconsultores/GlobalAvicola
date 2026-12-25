/**
 * SPEC 023 · E2E de `DEC-11` / `DEC-10` — el **destino** y el **transporte** del despacho de
 * huevos (`RR-40`, `RR-41`).
 *
 * Lo que se certifica aquí, con montaje por API y lectura de la verdad del servidor:
 *
 *   a) un despacho a **planta incubadora** (`destination_hatchery_id`) con transporte se
 *      registra `201` y el detalle (`GET /operations/{id}`) nombra la planta destino
 *      (`planta_destino`, `planta_destino_nombre`);
 *   b) el mismo despacho **sin** transporte responde `400` · `RR-41` «El transporte es
 *      obligatorio cuando los huevos se despachan a una planta incubadora», y no deja evento
 *      ni mueve el saldo;
 *   c) sin **ningún** destino responde `400` · `RR-40` «Indique el destino del despacho de
 *      huevos»;
 *   d) el despacho que declara **solo** granja destino (`destination_farm_id`) no exige
 *      transporte: `201`;
 *   e) el **formato anterior** —la incubadora de la planta en `hatchery_params[0]`— con
 *      transporte se registra `201` y su planta destino es la de la máquina.
 *
 * Cada caso crea su escenario y su saldo de huevos (`BR-02`: sin recolección no hay nada que
 * despachar); nada se apoya en datos residuales del entorno.
 */
import { expect, test, type APIRequestContext } from '@playwright/test'
import {
  API, cabeceraAdmin, crearEscenario, crearGranjaDestino, crearMaquinasDePlanta, empresaActiva, hoy, registrar,
  saldoDeHuevos, sufijo, type Escenario,
} from '../test-support/e2e-api'

test.describe.configure({ mode: 'serial' })

/** Huevos fértiles del escenario y cantidad de cada despacho. */
const HUEVOS = 4_000
const DESPACHADOS = 1_000

const MENSAJE_SIN_DESTINO = 'Indique el destino del despacho de huevos'
const MENSAJE_SIN_TRANSPORTE =
  'El transporte es obligatorio cuando los huevos se despachan a una planta incubadora'

let cab: { Authorization: string }

test.beforeAll(async ({ request }) => {
  cab = await cabeceraAdmin(request)
})

/** Escenario con saldo de huevos fértiles: `BR-02` exige recolección previa al despacho. */
async function escenarioConHuevos(request: APIRequestContext, prefijo: string): Promise<Escenario> {
  const esc = await crearEscenario(request, cab, prefijo, 'breeder')
  expect(await saldoDeHuevos(request, cab, esc.lotId), 'lote nuevo sin huevos').toBe(0)
  const recoleccion = await registrar(request, cab, {
    lot_id: esc.lotId, farm_id: esc.farmId, house_id: esc.houseId,
    event_type: 'egg_collection', event_date: hoy(),
    egg_movements: [{ egg_type: 'fertile', quantity: HUEVOS }],
  })
  expect(recoleccion.status(), await recoleccion.text()).toBe(201)
  expect(await saldoDeHuevos(request, cab, esc.lotId)).toBe(HUEVOS)
  return esc
}

/** Cuerpo de despacho del lote del escenario; cada caso añade su destino. */
function cuerpoDeDespacho(esc: Escenario, extra: any = {}) {
  return {
    lot_id: esc.lotId, farm_id: esc.farmId, house_id: esc.houseId,
    event_type: 'egg_dispatch', event_date: hoy(),
    egg_movements: [{ egg_type: 'fertile', quantity: DESPACHADOS }],
    ...extra,
  }
}

/** Transporte de la empresa: es lo que `RR-41` exige al despachar a planta. */
async function crearTransporte(request: APIRequestContext, prefijo = 'T23'): Promise<number> {
  const s = sufijo()
  const r = await request.post(`${API}/masters/transports`, { headers: cab, data: {
    company_id: empresaActiva(cab), name: `${prefijo}-transporte-${s}`, plate: `${prefijo}-${s}`,
  } })
  expect(r.status(), await r.text()).toBe(201)
  return (await r.json()).id as number
}

/** Nombre de la planta en el catálogo de la empresa (el que el detalle resuelve). */
async function nombreDePlanta(request: APIRequestContext, hatcheryId: number): Promise<string> {
  const r = await request.get(`${API}/masters/hatcheries?limit=100`, { headers: cab })
  expect(r.status(), await r.text()).toBe(200)
  const planta = (await r.json()).find((h: any) => Number(h.id) === Number(hatcheryId))
  expect(planta, `la planta ${hatcheryId} debe estar en el catálogo de la empresa`).toBeTruthy()
  return planta.name as string
}

/** Los tipos de evento registrados en el lote, tal como los devuelve el listado. */
async function tiposDelLote(request: APIRequestContext, lotId: number): Promise<string[]> {
  const r = await request.get(`${API}/operations?lot_id=${lotId}&limit=100`, { headers: cab })
  expect(r.status(), await r.text()).toBe(200)
  return (await r.json()).map((e: any) => e.event_type)
}

test('E2E-DEC11-01 · el despacho a planta incubadora con transporte se registra y el detalle nombra la planta', async ({ request }) => {
  const esc = await escenarioConHuevos(request, 'P23A')
  const planta = await crearMaquinasDePlanta(request, cab, 'P23')
  const transporte = await crearTransporte(request)

  const despacho = await registrar(request, cab, cuerpoDeDespacho(esc, {
    destination_hatchery_id: planta.hatcheryId, transport_id: transporte,
  }))
  const texto = await despacho.text()
  expect(despacho.status(), texto).toBe(201)
  const evento = JSON.parse(texto)
  expect(evento.destination_hatchery_id, 'la planta destino declarada debe persistirse').toBe(planta.hatcheryId)
  expect(evento.transport_id, 'el transporte declarado debe persistirse').toBe(transporte)

  // ── la verdad del servidor, leída del detalle ──
  const lectura = await request.get(`${API}/operations/${evento.id}`, { headers: cab })
  expect(lectura.status(), await lectura.text()).toBe(200)
  const detalle = await lectura.json()
  expect(detalle.planta_destino, 'el detalle resuelve la planta destino').toBe(planta.hatcheryId)
  expect(detalle.planta_destino_nombre, 'y su nombre, no el id')
    .toBe(await nombreDePlanta(request, planta.hatcheryId))
  expect(detalle.destination_hatchery_id).toBe(planta.hatcheryId)
  expect(detalle.transport_id).toBe(transporte)

  // El despacho sale del saldo del lote origen.
  expect(await saldoDeHuevos(request, cab, esc.lotId)).toBe(HUEVOS - DESPACHADOS)
})

test('E2E-DEC11-02 · el despacho a planta incubadora sin transporte se rechaza con RR-41', async ({ request }) => {
  const esc = await escenarioConHuevos(request, 'P23B')
  const planta = await crearMaquinasDePlanta(request, cab, 'P23')

  const sinTransporte = await registrar(request, cab, cuerpoDeDespacho(esc, {
    destination_hatchery_id: planta.hatcheryId,
  }))
  const texto = await sinTransporte.text()
  expect(sinTransporte.status(), texto).toBe(400)
  const cuerpo = JSON.parse(texto)
  expect(cuerpo.rule, 'la regla que decide es RR-41').toBe('RR-41')
  expect(cuerpo.detail, 'el mensaje se lee junto al dato').toBe(MENSAJE_SIN_TRANSPORTE)

  // Una negativa no deja evento ni mueve el saldo.
  expect(await tiposDelLote(request, esc.lotId), 'el despacho rechazado no debe persistirse')
    .not.toContain('egg_dispatch')
  expect(await saldoDeHuevos(request, cab, esc.lotId)).toBe(HUEVOS)

  // CONTROL · con el transporte que falta, el mismo cuerpo se registra: lo que rechazaba era
  // el transporte y no otra cosa.
  const conTransporte = await registrar(request, cab, cuerpoDeDespacho(esc, {
    destination_hatchery_id: planta.hatcheryId, transport_id: await crearTransporte(request),
  }))
  expect(conTransporte.status(), await conTransporte.text()).toBe(201)
})

test('E2E-DEC11-03 · el despacho de huevos sin ningún destino se rechaza con RR-40', async ({ request }) => {
  const esc = await escenarioConHuevos(request, 'P23C')

  // Ni planta, ni máquina de incubadora, ni granja destino: el despacho no dice a dónde va.
  const sinDestino = await registrar(request, cab, cuerpoDeDespacho(esc))
  const texto = await sinDestino.text()
  expect(sinDestino.status(), texto).toBe(400)
  const cuerpo = JSON.parse(texto)
  expect(cuerpo.rule, 'la regla que decide es RR-40').toBe('RR-40')
  expect(cuerpo.detail, 'el mensaje se lee junto al dato').toBe(MENSAJE_SIN_DESTINO)

  // Sin evento y sin salida de huevos.
  expect(await tiposDelLote(request, esc.lotId), 'el despacho rechazado no debe persistirse')
    .not.toContain('egg_dispatch')
  expect(await saldoDeHuevos(request, cab, esc.lotId)).toBe(HUEVOS)
})

test('E2E-DEC11-04 · el despacho solo a granja destino no exige transporte', async ({ request }) => {
  const esc = await escenarioConHuevos(request, 'P23D')
  const granjaDestino = await crearGranjaDestino(request, cab, 'P23')
  expect(granjaDestino, 'el destino es otra granja de la empresa').not.toBe(esc.farmId)

  const despacho = await registrar(request, cab, cuerpoDeDespacho(esc, {
    destination_farm_id: granjaDestino,
  }))
  const texto = await despacho.text()
  expect(despacho.status(), texto).toBe(201)
  const evento = JSON.parse(texto)
  expect(evento.destination_farm_id).toBe(granjaDestino)
  expect(evento.transport_id, 'a granja no se le exige transporte').toBeNull()
  expect(evento.destination_hatchery_id, 'sin planta no se inventa una planta destino').toBeNull()

  expect(await saldoDeHuevos(request, cab, esc.lotId)).toBe(HUEVOS - DESPACHADOS)
})

test('E2E-DEC11-05 · el formato anterior con la incubadora en hatchery_params se registra y su planta destino es la de la máquina', async ({ request }) => {
  const esc = await escenarioConHuevos(request, 'P23E')
  const planta = await crearMaquinasDePlanta(request, cab, 'P23')

  // Formato transitorio: la planta no viaja en el cuerpo, se deriva de la incubadora.
  const despacho = await registrar(request, cab, cuerpoDeDespacho(esc, {
    transport_id: await crearTransporte(request),
    hatchery_params: [{ incubator_id: planta.incubatorId }],
  }))
  const texto = await despacho.text()
  expect(despacho.status(), texto).toBe(201)
  const evento = JSON.parse(texto)
  expect(evento.destination_hatchery_id, 'la planta se deriva de la máquina declarada')
    .toBe(planta.hatcheryId)

  const detalle = await (await request.get(`${API}/operations/${evento.id}`, { headers: cab })).json()
  expect(detalle.planta_destino, 'el detalle resuelve la planta de la máquina').toBe(planta.hatcheryId)
  expect(detalle.planta_destino_nombre).toBe(await nombreDePlanta(request, planta.hatcheryId))
  expect(detalle.hatchery_params?.[0]?.incubator_id).toBe(planta.incubatorId)

  expect(await saldoDeHuevos(request, cab, esc.lotId)).toBe(HUEVOS - DESPACHADOS)
})
