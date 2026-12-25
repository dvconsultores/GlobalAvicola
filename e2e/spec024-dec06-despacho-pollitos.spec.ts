/**
 * SPEC 024 · E2E de `DEC-06` (fase 1) — la **granja destino** del despacho de pollitos
 * (`RR-42`).
 *
 * Lo que se certifica aquí, con montaje por API y lectura de la verdad del servidor:
 *
 *   a) un despacho de pollitos **sin** granja destino responde `400` · `RR-42` «Indique la
 *      granja destino del despacho de pollitos», y no deja evento ni mueve el saldo de
 *      pollitos viables del lote;
 *   b) con una granja destino **propia** (`crearGranjaDestino`) se registra `201` y el detalle
 *      (`GET /operations/{id}`) devuelve la misma `destination_farm_id`;
 *   c) con una granja destino de **otra** empresa responde `400` · `BR-07` («no encontrado»),
 *      sin persistir — y el mismo cuerpo con una granja propia es `201` (control);
 *   d) `RR-42` es del **despacho de pollitos**: el despacho de huevos sigue respondiendo
 *      `RR-40` sin destino y se registra `201` con granja destino y sin transporte.
 *
 * Cada caso crea su escenario y su lote de incubadora con pollitos nacidos viables —la cadena
 * documentada `egg_reception_hatchery → incubation_load → ovoscopy → transfer_to_hatcher →
 * birth_registration`—; nada se apoya en datos residuales del entorno.
 */
import { expect, test, type APIRequestContext } from '@playwright/test'
import {
  API, cabeceraAdmin, cabeceraAdminEnOtraEmpresa, crearEscenario, crearGranjaDestino,
  crearMaquinasDePlanta, hoy, registrar, type Escenario,
} from '../test-support/e2e-api'

test.describe.configure({ mode: 'serial' })

/** Pollitos nacidos en el escenario (`BR-21`: sanos + débiles = nacidos). */
const NACIDOS = 800
const SANOS = 780
const DEBILES = 20
/** Pollitos que despacha cada caso con éxito. */
const DESPACHADOS = 300
/** Huevos fértiles del escenario del despacho de huevos (`d`). */
const HUEVOS = 4_000
const HUEVOS_DESPACHADOS = 1_000

const MENSAJE_SIN_DESTINO = 'Indique la granja destino del despacho de pollitos'

let cab: { Authorization: string }

test.beforeAll(async ({ request }) => {
  cab = await cabeceraAdmin(request)
})

/**
 * Escenario de incubadora con **pollitos nacidos viables**: la cadena documentada de la
 * incubadora hasta el nacimiento (`P-05` / `SPEC 021`), que es lo que `BR-04` exige antes de
 * poder despachar pollitos.
 */
async function escenarioConPollitos(
  request: APIRequestContext, prefijo: string,
): Promise<Escenario> {
  const esc = await crearEscenario(request, cab, prefijo, 'hatchery')
  // `DEC-04` (`RR-37`): la carga declara la incubadora y la transferencia la nacedora.
  const maquinas = await crearMaquinasDePlanta(request, cab, prefijo)
  const comun = { lot_id: esc.lotId, farm_id: esc.farmId, house_id: esc.houseId, event_date: hoy() }

  const pasos: Array<[string, any]> = [
    ['egg_reception_hatchery', { egg_movements: [{ egg_type: 'fertile', quantity: 1000 }] }],
    ['incubation_load', { hatchery_params: [{ incubator_id: maquinas.incubatorId, quantity_loaded: 900, temperature: 37.6, humidity: 55, co2: 0.4, turning: true }] }],
    ['ovoscopy', { egg_movements: [{ egg_type: 'infertile', quantity: 50 }] }],
    ['transfer_to_hatcher', { hatchery_params: [{ hatcher_id: maquinas.hatcherId, quantity_transferred: 850, temperature: 36.9, humidity: 65 }] }],
    ['birth_registration', { bird_movements: [{ sex: 'mixed', quantity: NACIDOS }],
                             chicks_healthy: SANOS, chicks_weak: DEBILES }],
  ]
  for (const [tipo, extra] of pasos) {
    const r = await registrar(request, cab, { ...comun, event_type: tipo, ...extra })
    expect(r.status(), `${tipo}: ${await r.text()}`).toBe(201)
  }
  expect(await saldoDePollitos(request, cab, esc.lotId), 'el lote debe tener pollitos viables')
    .toBe(NACIDOS)
  return esc
}

/** Cuerpo de despacho de pollitos del lote del escenario; cada caso añade su destino. */
function cuerpoDeDespachoDePollitos(esc: Escenario, extra: any = {}) {
  return {
    lot_id: esc.lotId, farm_id: esc.farmId, house_id: esc.houseId,
    event_type: 'chick_dispatch', event_date: hoy(),
    bird_movements: [{ sex: 'mixed', quantity: DESPACHADOS }],
    ...extra,
  }
}

/**
 * Pollitos **viables** del lote, derivado igual que `get_viable_chick_balance`: nacidos menos
 * despachados, muertos y descartados (el escenario no registra muertes ni descartes).
 */
async function saldoDePollitos(
  request: APIRequestContext, cabecera: any, lotId: number,
): Promise<number> {
  const lista = await request.get(`${API}/operations?lot_id=${lotId}&limit=100`, { headers: cabecera })
  expect(lista.status()).toBe(200)
  const entradas = ['birth_registration']
  const salidas = ['chick_dispatch', 'mortality_recording', 'cull_recording']
  let total = 0
  for (const evento of await lista.json()) {
    if (evento.status === 'cancelled') continue
    if (!entradas.includes(evento.event_type) && !salidas.includes(evento.event_type)) continue
    const detalle = await (await request.get(`${API}/operations/${evento.id}`, { headers: cabecera })).json()
    const cantidad = (detalle.bird_movements ?? [])
      .reduce((a: number, m: any) => a + m.quantity, 0)
    total += entradas.includes(evento.event_type) ? cantidad : -cantidad
  }
  return total
}

/** Los tipos de evento registrados en el lote, tal como los devuelve el listado. */
async function tiposDelLote(request: APIRequestContext, lotId: number): Promise<string[]> {
  const r = await request.get(`${API}/operations?lot_id=${lotId}&limit=100`, { headers: cab })
  expect(r.status(), await r.text()).toBe(200)
  return (await r.json()).map((e: any) => e.event_type)
}

test('E2E-DEC06-01 · el despacho de pollitos sin granja destino se rechaza con RR-42', async ({ request }) => {
  const esc = await escenarioConPollitos(request, 'P24A')

  // Sin `destination_farm_id` el despacho de pollitos no dice a dónde lleva las aves.
  const sinDestino = await registrar(request, cab, cuerpoDeDespachoDePollitos(esc))
  const texto = await sinDestino.text()
  expect(sinDestino.status(), texto).toBe(400)
  const cuerpo = JSON.parse(texto)
  expect(cuerpo.rule, 'la regla que decide es RR-42').toBe('RR-42')
  expect(cuerpo.detail, 'el mensaje se lee junto al dato').toBe(MENSAJE_SIN_DESTINO)

  // Una negativa no deja evento ni mueve el saldo de pollitos viables.
  expect(await tiposDelLote(request, esc.lotId), 'el despacho rechazado no debe persistirse')
    .not.toContain('chick_dispatch')
  expect(await saldoDePollitos(request, cab, esc.lotId)).toBe(NACIDOS)
})

test('E2E-DEC06-02 · el despacho de pollitos con granja destino propia se registra y el detalle la conserva', async ({ request }) => {
  const esc = await escenarioConPollitos(request, 'P24B')
  const granjaDestino = await crearGranjaDestino(request, cab, 'P24')
  expect(granjaDestino, 'el destino es otra granja de la empresa').not.toBe(esc.farmId)

  const despacho = await registrar(request, cab, cuerpoDeDespachoDePollitos(esc, {
    destination_farm_id: granjaDestino,
  }))
  const texto = await despacho.text()
  expect(despacho.status(), texto).toBe(201)
  const evento = JSON.parse(texto)
  expect(evento.destination_farm_id, 'la granja destino declarada debe persistirse')
    .toBe(granjaDestino)

  // ── la verdad del servidor, leída del detalle ──
  const lectura = await request.get(`${API}/operations/${evento.id}`, { headers: cab })
  expect(lectura.status(), await lectura.text()).toBe(200)
  expect((await lectura.json()).destination_farm_id, 'el detalle devuelve la granja destino')
    .toBe(granjaDestino)

  // El despacho sale del saldo de pollitos viables del lote origen.
  expect(await saldoDePollitos(request, cab, esc.lotId)).toBe(NACIDOS - DESPACHADOS)
})

test('E2E-DEC06-03 · la granja destino de otra empresa se rechaza con BR-07', async ({ request }) => {
  const esc = await escenarioConPollitos(request, 'P24C')

  // La granja ajena la crea el administrador situado en la otra empresa: es de esa empresa.
  const { cabecera: adminAlla } = await cabeceraAdminEnOtraEmpresa(request)
  const ajena = await crearGranjaDestino(request, adminAlla, 'P24B')

  const cruzado = await registrar(request, cab, cuerpoDeDespachoDePollitos(esc, {
    destination_farm_id: ajena,
  }))
  const texto = await cruzado.text()
  expect(cruzado.status(), texto).toBe(400)
  const cuerpo = JSON.parse(texto)
  expect(cuerpo.rule, 'la pertenencia de la granja la decide BR-07').toBe('BR-07')
  expect(cuerpo.detail, 'la granja ajena se comporta como inexistente').toContain('no encontrado')

  // Sin evento y sin salida de pollitos.
  expect(await tiposDelLote(request, esc.lotId), 'el despacho rechazado no debe persistirse')
    .not.toContain('chick_dispatch')
  expect(await saldoDePollitos(request, cab, esc.lotId)).toBe(NACIDOS)

  // CONTROL · con una granja de la empresa el mismo cuerpo se registra: lo que rechazaba era
  // la pertenencia de la granja y no otra cosa.
  const propia = await crearGranjaDestino(request, cab, 'P24')
  const control = await registrar(request, cab, cuerpoDeDespachoDePollitos(esc, {
    destination_farm_id: propia,
  }))
  expect(control.status(), await control.text()).toBe(201)
  expect(await saldoDePollitos(request, cab, esc.lotId)).toBe(NACIDOS - DESPACHADOS)
})

test('E2E-DEC06-04 · el despacho de huevos no responde RR-42: sin destino es RR-40 y a granja destino se registra', async ({ request }) => {
  // `BR-02`: sin recolección no hay nada que despachar.
  const esc = await crearEscenario(request, cab, 'P24E', 'breeder')
  const recoleccion = await registrar(request, cab, {
    lot_id: esc.lotId, farm_id: esc.farmId, house_id: esc.houseId,
    event_type: 'egg_collection', event_date: hoy(),
    egg_movements: [{ egg_type: 'fertile', quantity: HUEVOS }],
  })
  expect(recoleccion.status(), await recoleccion.text()).toBe(201)

  const cuerpo = (extra: any = {}) => ({
    lot_id: esc.lotId, farm_id: esc.farmId, house_id: esc.houseId,
    event_type: 'egg_dispatch', event_date: hoy(),
    egg_movements: [{ egg_type: 'fertile', quantity: HUEVOS_DESPACHADOS }],
    ...extra,
  })

  // El despacho de huevos sin destino responde su propia regla (`RR-40`), no `RR-42`.
  const sinDestino = await registrar(request, cab, cuerpo())
  const textoSin = await sinDestino.text()
  expect(sinDestino.status(), textoSin).toBe(400)
  expect(JSON.parse(textoSin).rule, 'el despacho de huevos no responde RR-42').toBe('RR-40')

  // Con granja destino propia y sin transporte se registra: `RR-42` no es suya.
  const granjaDestino = await crearGranjaDestino(request, cab, 'P24')
  const despacho = await registrar(request, cab, cuerpo({ destination_farm_id: granjaDestino }))
  const texto = await despacho.text()
  expect(despacho.status(), texto).toBe(201)
  const evento = JSON.parse(texto)
  expect(evento.destination_farm_id).toBe(granjaDestino)
  expect(evento.transport_id, 'a granja no se le exige transporte').toBeNull()
})
