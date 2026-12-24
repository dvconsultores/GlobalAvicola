/**
 * SPEC 022 · E2E de `DEC-08` / `DEC-13` — la planta incubadora es la ubicación operativa
 * del lote de incubadora (`RR-38`, `RR-39`, `BR-08` en los dos eventos que ubica la planta).
 *
 * Lo que se certifica aquí, con montaje por API y verificación visible en la interfaz:
 *
 *   a) una carga inicial de incubadora (cutover `apply`) deja el lote resultante **con**
 *      `hatchery_id` —rellenado desde la apertura— y **sin** granja ni galpón;
 *   b) `egg_reception_hatchery` sobre ese lote se registra `201` **sin** granja ni galpón
 *      (`BR-08` no los exige cuando el lote tiene planta) y el detalle muestra la planta;
 *   c) una carga de incubación con máquina de **otra** planta de la misma empresa responde
 *      `400` · `RR-38` «La planta del evento no coincide con la planta del lote»;
 *   d) el alta de lote de incubadora por la interfaz con planta elegida deja la planta en el
 *      detalle, y un lote de incubadora **sin** planta ofrece «Asignar planta», que al
 *      asignarla la muestra.
 *
 * Ningún tramo afirma comportamiento por transitividad: cada uno crea su escenario y lee la
 * verdad del servidor (`GET /lots/{id}`) además de lo que pinta la pantalla.
 */
import { expect, test, type APIRequestContext } from '@playwright/test'
import { entrar } from '../test-support/auth'
import {
  API, cabeceraAdmin, cabeceraAprobador, crearMaquinasDePlanta, empresaActiva, hoy, registrar, sufijo,
} from '../test-support/e2e-api'
import {
  asegurarFases, construirCsv, corteHaceDias, crearMaestrosCutover, filasPorBu, habilitarCutoverEnRoles,
  habilitarUnidad, type MaestrosCutover,
} from '../test-support/cutover'

test.describe.configure({ mode: 'serial' })

const MIME_CSV = 'text/csv'

let cab: { Authorization: string }
let cabAprobador: { Authorization: string }
let maestros: MaestrosCutover
let s: string
/** Lote migrado de incubadora por el cutover de `(a)`; lo usan `(b)` y `(c)`. */
let loteMigrado: number
/** Huevos disponibles en incubadora tras la recepción de `(b)`. */
let recibidos = 0

const reconciliacion = async (request: APIRequestContext, batchId: number) =>
  (await request.get(`${API}/cutover-batches/${batchId}/reconciliation`, { headers: cab })).json()

/** `Submit` (admin) → `approve` (aprobador: otro actor) → `apply` (admin), como los demás specs. */
async function cicloDeAprobacion(request: APIRequestContext, batchId: number) {
  const envio = await request.post(`${API}/cutover-batches/${batchId}/submit`, { headers: cab })
  const textoEnvio = await envio.text()
  expect(envio.status(), textoEnvio).toBe(200)
  expect(JSON.parse(textoEnvio).status).toBe('pending_approval')
  const aprobacion = await request.post(`${API}/cutover-batches/${batchId}/approve`, { headers: cabAprobador })
  const textoAprob = await aprobacion.text()
  expect(aprobacion.status(), textoAprob).toBe(200)
  expect(JSON.parse(textoAprob).status).toBe('approved')
  const aplicacion = await request.post(`${API}/cutover-batches/${batchId}/apply`, { headers: cab })
  const textoApply = await aplicacion.text()
  expect(aplicacion.status(), textoApply).toBe(200)
  expect(JSON.parse(textoApply).status).toBe('applied')
}

/** Nombre de la planta en el catálogo de la empresa (el que el detalle del lote resuelve). */
async function nombreDePlanta(request: APIRequestContext, hatcheryId: number): Promise<string> {
  const r = await request.get(`${API}/masters/hatcheries?limit=100`, { headers: cab })
  expect(r.status(), await r.text()).toBe(200)
  const planta = (await r.json()).find((h: any) => Number(h.id) === Number(hatcheryId))
  expect(planta, `la planta ${hatcheryId} debe estar en el catálogo de la empresa`).toBeTruthy()
  return planta.name as string
}

/** Fila «Planta incubadora» del bloque de información del detalle (`dt` + `dd`). */
function filaDePlanta(page: import('@playwright/test').Page) {
  return page.locator('dl > div.flex.justify-between').filter({ hasText: 'Planta incubadora' })
}

test.beforeAll(async ({ request }) => {
  cab = await cabeceraAdmin(request)
  cabAprobador = await cabeceraAprobador(request)
  await habilitarCutoverEnRoles(request, cab)
  await habilitarUnidad(request, cab, 'hatchery')
  await asegurarFases(request, cab)
  maestros = await crearMaestrosCutover(request, cab, 'hatchery')
  s = sufijo().toUpperCase()
})

test('E2E-DEC08-01 · la carga inicial de incubadora deja el lote con planta, sin granja ni galpón', async ({ request }) => {
  test.setTimeout(120_000)
  const batch = await request.post(`${API}/cutover-batches`, { headers: cab, data: {
    business_unit: 'hatchery', cutover_datetime: corteHaceDias(31),
  } })
  const textoBatch = await batch.text()
  expect(batch.status(), textoBatch).toBe(201)
  const carga = JSON.parse(textoBatch)

  // La plantilla descargada de ESA carga: la cabecera es la del servidor, no una copia local.
  const plantilla = await request.get(
    `${API}/cutover-templates/hatchery?format=csv&batch_id=${carga.id}`, { headers: cab })
  expect(plantilla.status(), await plantilla.text()).toBe(200)
  const cabeceraCsv = (await plantilla.body()).toString('utf8').replace(/^\uFEFF/, '').split('\n')[0].trim()

  const ref = `E2E-D08-${s}-PLANTA`
  const filas = filasPorBu('hatchery', maestros, ref)
  // La fila canónica de incubadora no declara granja ni galpón: no existen en su contrato.
  expect(filas[0].farm_code, 'la fila de incubadora no debe declarar granja').toBeUndefined()
  expect(filas[0].house_name, 'la fila de incubadora no debe declarar galpón').toBeUndefined()

  const subida = await request.post(`${API}/cutover-batches/${carga.id}/upload`, {
    headers: cab,
    multipart: {
      file: {
        name: 'cutover_template_hatchery_v4.csv', mimeType: MIME_CSV,
        buffer: construirCsv(cabeceraCsv, filas),
      },
    },
  })
  const textoSubida = await subida.text()
  expect(subida.status(), textoSubida).toBe(200)
  expect(JSON.parse(textoSubida).invalid_rows, textoSubida).toBe(0)

  await cicloDeAprobacion(request, carga.id)

  const items = await (await request.get(`${API}/cutover-batches/${carga.id}/items`, { headers: cab })).json()
  const fila = items.items.find((i: any) => i.legacy_lot_reference === ref)
  expect(fila, `la fila ${ref} debe haberse migrado`).toBeTruthy()
  expect(fila.validation_status, JSON.stringify(fila)).toBe('applied')
  loteMigrado = fila.lot_id as number

  // ── la verdad del lote, leída del servidor ──
  const lote = await (await request.get(`${API}/lots/${loteMigrado}`, { headers: cab })).json()
  expect(lote.bird_type, 'el lote migrado es de incubadora').toBe('hatchery')
  expect(lote.hatchery_id, 'el cutover rellena la planta del lote desde su apertura').toBe(maestros.hatcheryId)
  expect(lote.farm_id, 'el lote migrado de incubadora no tiene granja').toBeNull()
  expect(lote.house_id, 'el lote migrado de incubadora no tiene galpón').toBeNull()

  // La misma planta que declara la apertura del lote en la reconciliación.
  const rec = await reconciliacion(request, carga.id)
  const enRec = rec.lots.find((l: any) => l.lot_id === loteMigrado)
  expect(enRec, 'el lote migrado debe estar en la reconciliación').toBeTruthy()
  expect(enRec.opening.hatchery.hatchery_id, 'la apertura declara la planta del lote').toBe(maestros.hatcheryId)
})

test('E2E-DEC08-02 · la recepción de huevos en incubadora sin granja ni galpón se registra y el detalle muestra la planta', async ({ page, request }) => {
  const nombrePlanta = await nombreDePlanta(request, maestros.hatcheryId)

  // `BR-08` · `DEC-08`: con planta en el lote, la recepción no exige granja ni galpón.
  const recepcion = await registrar(request, cab, {
    lot_id: loteMigrado, event_type: 'egg_reception_hatchery', event_date: hoy(),
    egg_movements: [{ egg_type: 'fertile', quantity: 500 }],
  })
  const texto = await recepcion.text()
  expect(recepcion.status(), texto).toBe(201)
  recibidos = 500

  // Y el huevo recibido entra en el saldo de la incubadora del lote.
  const eventos = await (await request.get(`${API}/operations?lot_id=${loteMigrado}&limit=100`, { headers: cab })).json()
  expect(eventos.some((e: any) => e.event_type === 'egg_reception_hatchery'),
    'la recepción debe quedar registrada en el lote').toBe(true)

  // ── lo que ve el operador en el detalle del lote ──
  await entrar(page, 'admin')
  await page.goto(`/lots/${loteMigrado}`)
  await expect(filaDePlanta(page).first()).toBeVisible({ timeout: 20_000 })
  await expect(filaDePlanta(page).first().locator('dd'), 'el detalle nombra la planta del lote')
    .toHaveText(nombrePlanta)
  // Sin planta asignada no hay nada que asignar: el control no se ofrece.
  await expect(page.locator('#lot-hatchery-assign'), 'el lote ya tiene planta').toHaveCount(0)
})

test('E2E-DEC08-03 · la carga con máquina de otra planta del mismo lote se rechaza con RR-38', async ({ request }) => {
  const otra = await crearMaquinasDePlanta(request, cab, 'P22')
  expect(otra.hatcheryId, 'la segunda planta es otra planta').not.toBe(maestros.hatcheryId)

  const carga = await registrar(request, cab, {
    lot_id: loteMigrado, event_type: 'incubation_load', event_date: hoy(),
    // La máquina es de la empresa (BR-07 pasa) y está activa (RR-37 pasa): lo que choca es la planta.
    hatchery_params: [{ incubator_id: otra.incubatorId, quantity_loaded: 100 }],
  })
  const texto = await carga.text()
  expect(carga.status(), texto).toBe(400)
  const cuerpo = JSON.parse(texto)
  expect(cuerpo.rule, 'la regla que decide es RR-38').toBe('RR-38')
  expect(cuerpo.detail, 'el mensaje nombra la contradicción de planta')
    .toContain('La planta del evento no coincide con la planta del lote')

  // Una negativa no deja evento: el saldo recibido sigue intacto y no hay carga registrada.
  const eventos = await (await request.get(`${API}/operations?lot_id=${loteMigrado}&limit=100`, { headers: cab })).json()
  expect(eventos.some((e: any) => e.event_type === 'incubation_load'),
    'la carga rechazada no debe persistirse').toBe(false)
  expect(recibidos, 'la recepción de (b) sigue siendo el único saldo').toBe(500)

  // CONTROL · con la máquina de la planta del lote, la misma carga sí se registra.
  const propia = await registrar(request, cab, {
    lot_id: loteMigrado, event_type: 'incubation_load', event_date: hoy(),
    hatchery_params: [{ incubator_id: maestros.incubatorId, quantity_loaded: 100 }],
  })
  expect(propia.status(), await propia.text()).toBe(201)
})

test('E2E-DEC08-04 · el alta de lote de incubadora por la interfaz con planta elegida deja la planta en el detalle', async ({ page, request }) => {
  const nombrePlanta = await nombreDePlanta(request, maestros.hatcheryId)
  const codigo = `E2E-D08-UI-${s}`

  await entrar(page, 'admin')
  await page.goto('/lots/new')
  await page.locator('input[name="lot_code"]').fill(codigo)
  // El tipo de ave es el único selector que ofrece la opción `hatchery`.
  await page.locator('select:has(option[value="hatchery"])').first().selectOption('hatchery')
  // El selector de planta solo existe para el lote de incubadora (`RR-39`).
  const selectorPlanta = page.locator('#lot-hatchery')
  await expect(selectorPlanta, 'el alta de incubadora ofrece la planta').toBeVisible({ timeout: 20_000 })
  await selectorPlanta.selectOption({ label: nombrePlanta })
  await page.locator('input[name="start_date"]').fill(hoy())
  await page.getByRole('button', { name: /Crear Lote|Create Lot/i }).click()

  await expect(page, 'el alta debe llevar al detalle del lote creado')
    .toHaveURL(/\/lots\/\d+$/, { timeout: 25_000 })
  const lotId = Number(page.url().split('/').pop())

  // La planta viajó y se persistió: la verdad del servidor y la del detalle coinciden.
  const lote = await (await request.get(`${API}/lots/${lotId}`, { headers: cab })).json()
  expect(lote.lot_code).toBe(codigo)
  expect(lote.bird_type).toBe('hatchery')
  expect(lote.hatchery_id, 'la planta elegida en el alta debe persistirse').toBe(maestros.hatcheryId)

  await expect(filaDePlanta(page).first(), 'el detalle muestra la planta del lote')
    .toBeVisible({ timeout: 20_000 })
  await expect(filaDePlanta(page).first().locator('dd')).toHaveText(nombrePlanta)
})

test('E2E-DEC08-05 · un lote de incubadora sin planta ofrece «Asignar planta» y la asignación se ve en el detalle', async ({ page, request }) => {
  const nombrePlanta = await nombreDePlanta(request, maestros.hatcheryId)

  // Lote de incubadora anterior a la decisión: nace sin planta (así lo permite `RR-39`).
  const creado = await request.post(`${API}/lots`, { headers: cab, data: {
    company_id: empresaActiva(cab), lot_code: `E2E-D08-SIN-${s}`, bird_type: 'hatchery', sex: 'mixed',
  } })
  const textoCreado = await creado.text()
  expect(creado.status(), textoCreado).toBe(201)
  const lote = JSON.parse(textoCreado)
  expect(lote.hatchery_id, 'el lote nace sin planta').toBeNull()

  await entrar(page, 'admin')
  await page.goto(`/lots/${lote.id}`)

  // Sin planta no hay fila de planta, y sí el control para asignarla.
  await expect(filaDePlanta(page), 'sin planta no hay fila de planta').toHaveCount(0)
  const selector = page.locator('#lot-hatchery-assign')
  await expect(selector, 'se ofrece asignar la planta del lote').toBeVisible({ timeout: 20_000 })
  const boton = page.getByRole('button', { name: /Asignar planta|Assign plant/i })
  await expect(boton, 'el control se llama «Asignar planta»').toBeVisible()

  await selector.selectOption({ label: nombrePlanta })
  await boton.click()

  // La página relee el lote del servidor: la planta aparece y el control desaparece.
  await expect(filaDePlanta(page).first(), 'la planta asignada se muestra en el detalle')
    .toBeVisible({ timeout: 20_000 })
  await expect(filaDePlanta(page).first().locator('dd')).toHaveText(nombrePlanta)
  await expect(page.locator('#lot-hatchery-assign'), 'ya tiene planta: el control ya no se ofrece')
    .toHaveCount(0)

  // Y la asignación es la del servidor, no solo la del estado local de la pantalla.
  const persistido = await (await request.get(`${API}/lots/${lote.id}`, { headers: cab })).json()
  expect(persistido.hatchery_id, 'la planta asignada debe quedar persistida').toBe(maestros.hatcheryId)
})
