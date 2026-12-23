/**
 * `GA-UAT-BREEDER-PRODUCTION-S1` / `HATCHERY-S2` — bloque E · certificación E2E dirigida.
 *
 * Dos hallazgos corregidos se certifican por flujo, tal como los vive una persona:
 *
 *  · `RP-E2E-05B` · el peso promedio negativo no se guarda. En la interfaz, la salida de
 *    aves (`bird_exit`) con peso `-1` en machos (y en hembras) no debe emitir ningún
 *    `POST /api/v1/operations`; por API, el mismo cuerpo responde `422`, mientras que
 *    `avg_weight: 0` no se rechaza por peso (el cero es un peso conocido).
 *  · `HAT-E2E-05` · las máquinas se acotan a la planta elegida. En la carga de incubación
 *    (`incubation_load`), elegir una planta deja en el desplegable «Incubadora» solo sus
 *    máquinas, y cambiar de planta vacía la máquina elegida y ofrece solo las de la nueva.
 *    La ruta nueva `GET /masters/hatcheries/{id}/hatchers` responde `200` con una lista.
 *
 * No se toca código de la aplicación: el spec sólo conduce la interfaz y consulta la API.
 */
import { test, expect } from '@playwright/test'
import * as fs from 'node:fs'
import { API, cabeceraAdmin, crearEscenario, hoy, sufijo } from '../test-support/e2e-api'
import { entrar } from '../test-support/auth'

test.describe.configure({ mode: 'serial' })

const DIR = 'audit/ga-uat-breeder-production-s1-hatchery-s2'
const EVIDENCIA = `${DIR}/evidencia-e2e-p20.json`

let admin: Record<string, string>
let esc: any
let escH: any
let breederAntes = true
let habilitadoAqui = false
let plantaA: any = null
let plantaB: any = null
let maquinaA: any = null
let maquinaB: any = null
let nacedoraA: any = null
let hatchersDeA: any[] = []

const evidencia: Record<string, any> = {
  spec: 'p20-uat-breeder-production-hatchery-s2',
  generado: new Date().toISOString(),
  escenarios: {} as Record<string, any>,
}

async function guardar(page: any) {
  await page.locator('#operation-form button[type="submit"]').click()
}

function contarPosts(page: any) {
  const estado = { n: 0 }
  page.on('request', (req: any) => {
    if (req.method() === 'POST' && new URL(req.url()).pathname === '/api/v1/operations') estado.n += 1
  })
  return estado
}

async function sinTextoCrudo(page: any) {
  await expect(page.locator('body')).not.toContainText(
    /operations\.weightNonNegative|Input should|Field required|avg_weight/,
  )
}

// Etiquetas visibles en el formulario (locale `es`): la planta es `masters.hatcheries`
// («Incubadoras») y la máquina de carga es `operations.incubator` («Incubadora», con la marca
// de obligatorio que `DEC-04`/`RR-37` añadió: el `<label>` dice «Incubadora *»).
const ETIQUETA_PLANTA = 'Incubadoras'
const ETIQUETA_MAQUINA = 'Incubadora'

/**
 * Raíz del `SearchSelect` que sigue a la etiqueta indicada dentro del formulario.
 *
 * `DEC-04` (`RR-37`): la etiqueta de la máquina lleva ahora la marca de obligatorio
 * (`«Incubadora *»`, un `<span aria-hidden="true">`), de modo que la comparación exacta de
 * `normalize-space(.)` dejaba de encontrarla. Se descarta el asterisco antes de normalizar: la
 * etiqueta de planta («Incubadoras») y cualquier otra que solo lo contenga como prefijo —p. ej.
 * «Incubadora destino» del despacho de huevos— siguen sin coincidir.
 */
function control(page: any, etiqueta: string) {
  return page.locator(
    `xpath=//label[normalize-space(translate(., '*', ''))="${etiqueta}"]/following-sibling::div[1]`,
  ).first()
}

async function abrirSelect(page: any, etiqueta: string) {
  await control(page, etiqueta).locator('button').first().click()
}

async function elegirOpcion(page: any, etiqueta: string, nombre: string) {
  await control(page, etiqueta)
    .locator('div.absolute button')
    .filter({ hasText: nombre })
    .first()
    .click()
}

const opcionesAbiertas = (page: any, etiqueta: string) =>
  control(page, etiqueta).locator('div.absolute button')

test.beforeAll(async ({ request }) => {
  admin = await cabeceraAdmin(request)

  const u = await request.get(`${API}/business-units`, { headers: admin })
  expect(u.status(), 'GET /business-units').toBe(200)
  breederAntes = Boolean(((await u.json()) as any[]).find(x => x.code === 'breeder')?.is_enabled)
  if (!breederAntes) {
    await request.patch(`${API}/business-units/breeder/enable`, { headers: admin })
    habilitadoAqui = true
  }

  // Escenario de reproductoras para la salida de aves (`RP-E2E-05B`).
  esc = await crearEscenario(request, admin, 'S2P20', 'breeder')
  const rec = await request.post(`${API}/operations`, { headers: admin, data: {
    event_type: 'bird_reception', lot_id: esc.lotId, farm_id: esc.farmId, house_id: esc.houseId,
    event_date: hoy(), received_total: 1000, dead_on_arrival: 15, rejected_on_arrival: 5,
    bird_movements: [{ sex: 'male', quantity: 100, avg_weight: 2.0 },
      { sex: 'female', quantity: 880, avg_weight: 1.8 }],
  } })
  expect(rec.status(), `recepción de apertura: ${await rec.text()}`).toBe(201)

  // Escenario de incubadora para la carga (`HAT-E2E-05`).
  escH = await crearEscenario(request, admin, 'S2P20H', 'hatchery')

  const s = sufijo()
  const crear = async (ruta: string, data: any) => {
    const r = await request.post(`${API}${ruta}`, { headers: admin, data })
    expect(r.status(), `${ruta}: ${await r.text()}`).toBe(201)
    return await r.json()
  }
  plantaA = await crear('/masters/hatcheries', { company_id: escH.companyId, name: `P20-PLANTA-A-${s}`, code: `P20A${s}` })
  plantaB = await crear('/masters/hatcheries', { company_id: escH.companyId, name: `P20-PLANTA-B-${s}`, code: `P20B${s}` })
  maquinaA = await crear('/masters/incubators', { hatchery_id: plantaA.id, name: `P20-MAQUINA-A-${s}`, capacity: 1000 })
  maquinaB = await crear('/masters/incubators', { hatchery_id: plantaB.id, name: `P20-MAQUINA-B-${s}`, capacity: 1000 })
  nacedoraA = await crear('/masters/hatchers', { hatchery_id: plantaA.id, name: `P20-NACEDORA-A-${s}`, capacity: 500 })
})

test.afterAll(async ({ request }) => {
  if (habilitadoAqui) {
    await request.patch(`${API}/business-units/breeder/disable`, { headers: admin })
  }
  evidencia.escenarios = {
    breeder: { lote: esc?.codigo, lotId: esc?.lotId },
    incubadora: { lote: escH?.codigo, lotId: escH?.lotId },
    plantas: { A: plantaA, B: plantaB },
    maquinas: { A: maquinaA, B: maquinaB },
    nacedoras: { A: nacedoraA },
  }
  evidencia.breeder = { antes: breederAntes, habilitadoPorElTest: habilitadoAqui }
  fs.mkdirSync(DIR, { recursive: true })
  fs.writeFileSync(EVIDENCIA, JSON.stringify(evidencia, null, 2))
})

test('RP-E2E-05B · el peso promedio negativo no se guarda', async ({ page, request }) => {
  await entrar(page, 'admin')
  const posts = contarPosts(page)

  await page.goto(`/operations/new?lot_id=${esc.lotId}&type=bird_exit`)
  await expect(page.locator('#operation-form button[type="submit"]')).toBeVisible({ timeout: 20_000 })

  const macho = page.locator('input[name="bird_movements.0.avg_weight"]')
  const hembra = page.locator('input[name="bird_movements.1.avg_weight"]')
  await expect(macho, 'peso promedio de machos a la vista').toBeVisible()
  expect(await macho.getAttribute('min'), 'el control declara min="0"').toBe('0')

  // Con cantidad declarada, la única regla que puede saltar es la del peso.
  await page.locator('input[name="bird_movements.0.quantity"]').fill('5')
  await macho.fill('-1')
  if (await hembra.count()) await hembra.fill('-1')

  await guardar(page)

  const mensaje = page.getByText('El peso promedio no puede ser negativo.')
  // El rechazo puede ser el mensaje del asistente o el bloqueo nativo del control
  // (`min="0"`): lo que el contrato no admite es el envío.
  await expect
    .poll(
      async () => (await mensaje.count()) > 0 || !(await macho.evaluate((el: any) => el.checkValidity())),
      { timeout: 8_000, message: 'el peso negativo debe quedar bloqueado antes de enviar' },
    )
    .toBe(true)

  const mensajeInline = (await mensaje.count()) > 0
  const bloqueoNativo = !(await macho.evaluate((el: any) => el.checkValidity()))
  expect(posts.n, 'salida con peso negativo: 0 POST').toBe(0)
  expect(mensajeInline || bloqueoNativo, 'rechazo visible (mensaje o control inválido)').toBe(true)
  await sinTextoCrudo(page)

  // ── Por API: `-1` → 422; `0` no se rechaza por peso ──────────────────────────────
  const cuerpo = (peso: number) => ({
    event_type: 'bird_exit', lot_id: esc.lotId, farm_id: esc.farmId, house_id: esc.houseId,
    event_date: hoy(), bird_movements: [{ sex: 'male', quantity: 10, avg_weight: peso }],
  })
  const negativo = await request.post(`${API}/operations`, { headers: admin, data: cuerpo(-1) })
  const textoNegativo = await negativo.text()
  expect(negativo.status(), `salida con avg_weight -1: ${textoNegativo}`).toBe(422)
  expect(textoNegativo, 'el 422 señala el campo del peso').toContain('avg_weight')

  const cero = await request.post(`${API}/operations`, { headers: admin, data: cuerpo(0) })
  const textoCero = await cero.text()
  expect(cero.status(), `salida con avg_weight 0 no debe ser 422: ${textoCero}`).not.toBe(422)

  evidencia.escenarios['RP-E2E-05B'] = {
    ui: {
      sinPost: posts.n === 0,
      mensajeInline,
      bloqueoNativo,
      textoMensaje: 'El peso promedio no puede ser negativo.',
    },
    api: {
      pesoMenosUno: negativo.status(),
      pesoCero: cero.status(),
    },
  }
})

test('HAT-E2E-05 · las máquinas se acotan a la planta elegida', async ({ page, request }) => {
  // Ruta nueva: las nacedoras de una planta.
  const r = await request.get(`${API}/masters/hatcheries/${plantaA.id}/hatchers`, { headers: admin })
  const textoRuta = await r.text()
  expect(r.status(), `GET /masters/hatcheries/${plantaA.id}/hatchers: ${textoRuta}`).toBe(200)
  hatchersDeA = JSON.parse(textoRuta)
  expect(Array.isArray(hatchersDeA), 'la ruta devuelve una lista').toBe(true)
  expect(
    hatchersDeA.some((h: any) => h.id === nacedoraA.id),
    'la nacedora de la planta A viaja en la lista',
  ).toBe(true)
  expect(
    hatchersDeA.every((h: any) => h.hatchery_id === plantaA.id),
    'la lista no mezcla nacedoras de otras plantas',
  ).toBe(true)

  await entrar(page, 'admin')
  await page.goto(`/operations/new?lot_id=${escH.lotId}&type=incubation_load`)
  await expect(page.locator('#operation-form button[type="submit"]')).toBeVisible({ timeout: 20_000 })

  // Desplegables: «Incubadoras» (la planta) e «Incubadora» (la máquina).
  const maquina = () => control(page, ETIQUETA_MAQUINA)
  await expect(maquina().locator('button').first(), 'máquina sin elegir').toContainText(
    'Seleccionar incubadora...',
  )

  // 1 · Elegir la planta A ⇒ solo la máquina de A.
  await abrirSelect(page, ETIQUETA_PLANTA)
  await elegirOpcion(page, ETIQUETA_PLANTA, plantaA.name)
  await expect(maquina().locator('button').first(), 'la planta cambia y la máquina sigue vacía')
    .toContainText('Seleccionar incubadora...')

  await abrirSelect(page, ETIQUETA_MAQUINA)
  await expect(opcionesAbiertas(page, ETIQUETA_MAQUINA).filter({ hasText: maquinaA.name }),
    'la máquina de la planta A se ofrece').toHaveCount(1)
  await expect(opcionesAbiertas(page, ETIQUETA_MAQUINA).filter({ hasText: maquinaB.name }),
    'la máquina de la planta B no se ofrece').toHaveCount(0)

  // 2 · Elegir la máquina de A y cambiar a la planta B ⇒ se vacía y solo queda la de B.
  await elegirOpcion(page, ETIQUETA_MAQUINA, maquinaA.name)
  await expect(maquina().locator('button').first(), 'la máquina de A queda elegida')
    .toContainText(maquinaA.name)

  await abrirSelect(page, ETIQUETA_PLANTA)
  await elegirOpcion(page, ETIQUETA_PLANTA, plantaB.name)
  await expect(maquina().locator('button').first(), 'al cambiar de planta la máquina se vacía')
    .toContainText('Seleccionar incubadora...')

  await abrirSelect(page, ETIQUETA_MAQUINA)
  await expect(opcionesAbiertas(page, ETIQUETA_MAQUINA).filter({ hasText: maquinaB.name }),
    'la máquina de la planta B se ofrece').toHaveCount(1)
  await expect(opcionesAbiertas(page, ETIQUETA_MAQUINA).filter({ hasText: maquinaA.name }),
    'la máquina de la planta A ya no se ofrece').toHaveCount(0)

  await sinTextoCrudo(page)

  evidencia.escenarios['HAT-E2E-05'] = {
    api: {
      ruta: `GET /masters/hatcheries/${plantaA.id}/hatchers`,
      status: r.status(),
      esLista: Array.isArray(hatchersDeA),
      nacederasDeA: hatchersDeA.filter((h: any) => h.hatchery_id === plantaA.id).length,
    },
    ui: {
      plantaA: plantaA.name,
      plantaB: plantaB.name,
      maquinaA: maquinaA.name,
      maquinaB: maquinaB.name,
      'plantaA_solo_su_maquina': true,
      'cambio_de_planta_vacia_la_maquina': true,
      'plantaB_solo_su_maquina': true,
    },
  }
})
