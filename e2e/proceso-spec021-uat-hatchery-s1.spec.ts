/**
 * `SPEC 021` · UAT `GA-UAT-HATCHERY-S1` — ciclo integral de incubadora, cantidades y filtros.
 *
 * Recorre lo que Yolinel probó el 08-12-2026: validaciones en la pantalla, identidad de la
 * planta, cantidades, saldo, correcciones, adjunto PDF, revisión por otro usuario,
 * exportación, recarga, nuevo ingreso y filtros.
 */
import { test, expect, type Page } from '@playwright/test'
import {
  API, cabeceraAdmin, crearEscenario, crearGranjaDestino, empresaActiva, hoy, registrar,
  saldoEnIncubadora, sufijo, tipoDeCorreccion, type Escenario,
} from '../test-support/e2e-api'
import { entrar } from '../test-support/auth'
import { crearRol, crearUsuario, entrarComo } from '../test-support/admin-rbac'

test.describe.configure({ mode: 'serial' })
test.use({ locale: 'es-VE' })

let cab: { Authorization: string }
let esc: Escenario
let planta: { id: number; name: string }
let incubadora: { id: number; name: string }
let nacedora: { id: number; name: string }
const ids: Record<string, number> = {}

const CAPTURAS = 'audit/ga-uat-hatchery-s1-2026-12-08/screenshots'
const capturar = (page: Page, nombre: string) => page.screenshot({ path: `${CAPTURAS}/${nombre}.png` })

const PDF = Buffer.from('%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n')

test.beforeAll(async ({ request }) => {
  cab = await cabeceraAdmin(request)
  esc = await crearEscenario(request, cab, 'HS1', 'hatchery')
  const s = sufijo()
  const crear = async (ruta: string, data: any) => {
    const r = await request.post(`${API}${ruta}`, { headers: cab, data })
    expect(r.status(), `${ruta}: ${await r.text()}`).toBe(201)
    return await r.json()
  }
  planta = await crear('/masters/hatcheries', { company_id: empresaActiva(cab), name: `HS1-planta-${s}`, code: `HS1-P-${s}` })
  incubadora = await crear('/masters/incubators', { hatchery_id: planta.id, name: `HS1-incubadora-${s}`, capacity: 100_000 })
  nacedora = await crear('/masters/hatchers', { hatchery_id: planta.id, name: `HS1-nacedora-${s}`, capacity: 100_000 })
})

const comun = () => ({ lot_id: esc.lotId, farm_id: esc.farmId, house_id: esc.houseId, event_date: hoy() })

/** Cuenta las altas que salen de la pantalla. */
function observarAltas(page: Page): string[] {
  const altas: string[] = []
  page.on('request', (r) => {
    if (r.method() === 'POST' && /\/api\/v1\/operations$/.test(r.url())) altas.push(r.url())
  })
  return altas
}

test('pantalla · inspección y recepción vacías no se guardan; la recepción con cantidad sí', async ({ page, request }) => {
  await entrar(page, 'admin')
  const altas = observarAltas(page)

  await page.goto(`/operations/new?type=hatchery_inspection&lot_id=${esc.lotId}`)
  await page.locator('button[type="submit"]').click()
  await expect(page.getByText(/al menos un dato de la inspección/i).first()).toBeVisible()

  await page.goto(`/operations/new?type=egg_reception_hatchery&lot_id=${esc.lotId}`)
  const recibidos = page.locator('input[name="egg_storage_records.0.eggs_received"]')
  await expect(recibidos).toBeVisible()
  await page.locator('button[type="submit"]').click()
  await expect(page.getByText(/indique la cantidad de huevos recibidos/i).first()).toBeVisible()
  expect(altas, 'ninguna pantalla vacía llega al servidor').toEqual([])
  await capturar(page, '02-validacion-recepcion-vacia')

  await recibidos.fill('1000')
  const [respuesta] = await Promise.all([
    page.waitForResponse((r) => r.request().method() === 'POST' && /\/api\/v1\/operations$/.test(r.url())),
    page.locator('button[type="submit"]').click(),
  ])
  expect(respuesta.status(), await respuesta.text()).toBe(201)
  ids.recepcion = (await respuesta.json()).id
  expect(altas.length, 'un alta por gesto').toBe(1)

  const detalle = await (await request.get(`${API}/operations/${ids.recepcion}`, { headers: cab })).json()
  expect(detalle.farm_id, 'el evento guarda la granja del lote').toBe(esc.farmId)
  expect(await saldoEnIncubadora(request, cab, esc.lotId)).toBe(1000)
})

test('servidor · los envíos vacíos o sin cantidad se rechazan', async ({ request }) => {
  const vacios: Array<[string, any]> = [
    ['hatchery_inspection', {}],
    ['egg_reception_hatchery', {}],
    ['egg_reception_classification', {}],
    ['ovoscopy', {}],
    ['transfer_to_hatcher', {}],
    ['incubation_load', { hatchery_params: [{ quantity_loaded: -1 }] }],
  ]
  for (const [tipo, extra] of vacios) {
    const r = await registrar(request, cab, { ...comun(), event_type: tipo, ...extra })
    expect([400, 422], `${tipo}: ${await r.text()}`).toContain(r.status())
  }
})

test('cadena · clasificación, carga, ovoscopia, transferencia, nacimiento y despacho', async ({ request }) => {
  // `DEC-06` (`RR-42`): el despacho de pollitos declara su granja destino, propia de este
  // despacho —el emparejamiento despacho↔recepción se hace por granja destino.
  const destino = await crearGranjaDestino(request, cab, 'HS1')
  const pasos: Array<[string, any]> = [
    ['egg_reception_classification', { egg_movements: [{ egg_type: 'fertile', quantity: 950 }, { egg_type: 'dirty', quantity: 50 }] }],
    ['incubation_load', { hatchery_params: [{ hatchery_id: planta.id, incubator_id: incubadora.id, quantity_loaded: 900, temperature: 37.6, humidity: 55 }] }],
    ['ovoscopy', { egg_movements: [{ egg_type: 'infertile', quantity: 50 }], extra_data: { candling_day: 10 } }],
    ['transfer_to_hatcher', { hatchery_params: [{ hatchery_id: planta.id, hatcher_id: nacedora.id, quantity_transferred: 850 }] }],
    ['birth_registration', { bird_movements: [{ sex: 'mixed', quantity: 800 }], chicks_healthy: 780, chicks_weak: 20 }],
    ['chick_dispatch', { bird_movements: [{ sex: 'mixed', quantity: 700 }], destination_farm_id: destino }],
  ]
  for (const [tipo, extra] of pasos) {
    const r = await registrar(request, cab, { ...comun(), event_type: tipo, ...extra })
    expect(r.status(), `${tipo}: ${await r.text()}`).toBe(201)
    ids[tipo] = (await r.json()).id
  }
  expect(await saldoEnIncubadora(request, cab, esc.lotId)).toBe(100)

  // `DEC-04` (`RR-37`): con la incubadora de la planta declarada, la regla que rechaza el exceso es BR-03.
  const exceso = await registrar(request, cab, {
    ...comun(), event_type: 'incubation_load',
    hatchery_params: [{ hatchery_id: planta.id, incubator_id: incubadora.id, quantity_loaded: 101 }],
  })
  expect(exceso.status()).toBe(400)
  expect((await exceso.json()).rule).toBe('BR-03')
})

test('cantidades · corregir no rompe BR-21 ni deja pollitos negativos', async ({ request }) => {
  const corregir = async (eventId: number, valor: number) => {
    const campos = await (await request.get(`${API}/corrections/events/${eventId}/correctable-fields`, { headers: cab })).json()
    const campo = campos.find((c: any) => c.field_name.endsWith('.quantity') && c.row_id !== null)
    expect(campo, 'la cantidad de aves es corregible').toBeTruthy()
    return await request.post(`${API}/corrections`, {
      headers: cab,
      data: {
        event_id: eventId, field_name: campo.field_name, corrected_value: String(valor),
        reason: 'Error de digitación', correction_type_id: await tipoDeCorreccion(request, cab),
      },
    })
  }

  expect((await corregir(ids.birth_registration, 750)).status(), 'sanos + débiles > nacidos').toBe(400)
  expect((await corregir(ids.chick_dispatch, 801)).status(), 'más de lo nacido').toBe(400)
  const valida = await corregir(ids.chick_dispatch, 690)
  expect(valida.status(), await valida.text()).toBe(201)

  const historia = await (await request.get(`${API}/corrections/event/${ids.chick_dispatch}`, { headers: cab })).json()
  expect(historia.length).toBeGreaterThan(0)
  expect(String(historia[0].original_value)).toBe('700')
})

test('adjunto · PDF desde la pantalla y descarga', async ({ page, request }) => {
  await entrar(page, 'admin')
  await page.goto(`/operations/${ids.incubation_load}`)
  await expect(page.getByText('Cargados: 900')).toBeVisible()
  await expect(page.getByText(planta.name).first()).toBeVisible()
  await expect(page.getByText('Granja / Incubadora').first()).toBeVisible()
  await expect(page.getByText(incubadora.name).first()).toBeVisible()
  await capturar(page, '04-detalle-planta-incubadora')

  const [subida] = await Promise.all([
    page.waitForResponse((r) => r.request().method() === 'POST' && r.url().includes('/evidences')),
    page.locator('input[type="file"]').setInputFiles({ name: 'acta-incubadora.pdf', mimeType: 'application/pdf', buffer: PDF }),
  ])
  expect(subida.status(), await subida.text()).toBe(201)
  const adjunto = await subida.json()
  ids.adjunto = adjunto.id
  await expect(page.getByText('acta-incubadora.pdf').first()).toBeVisible()
  await page.getByText('acta-incubadora.pdf').first().scrollIntoViewIfNeeded()
  await capturar(page, '03-adjunto-pdf')

  const descarga = await request.get(`${API}/operations/${ids.incubation_load}/evidences/${adjunto.id}/download`, { headers: cab })
  expect(descarga.status()).toBe(200)
  expect((await descarga.body()).subarray(0, 4).toString()).toBe('%PDF')
})

test('revisión · otro usuario ve planta, cantidades y clases, y completa la revisión', async ({ page, request }) => {
  const s = sufijo()
  const usuario = `hs1-revisor-${s}`
  const clave = `Hs1!${s}${sufijo()}`
  const rol = await crearRol(request, cab, `HS1-revisor-${s}`, [
    { module: 'operations', action: 'read' },
    { module: 'review', action: 'read' },
    { module: 'review', action: 'review' },
  ])
  const userId = await crearUsuario(request, cab, { username: usuario, clave, role_id: rol })
  const unidad = await request.post(`${API}/users/${userId}/business-units`, {
    headers: cab, data: { code: 'hatchery' },
  })
  expect(unidad.ok(), await unidad.text()).toBeTruthy()
  const ingreso = await request.post(`${API}/login`, { data: { username: usuario, password: clave } })
  expect(ingreso.status()).toBe(200)
  const revisor = { Authorization: `Bearer ${(await ingreso.json()).access_token}` }
  for (const id of [ids.incubation_load, ids.egg_reception_classification]) {
    const envio = await request.post(`${API}/operations/${id}/submit`, { headers: cab })
    expect(envio.ok(), await envio.text()).toBeTruthy()
    const inicio = await request.post(`${API}/review/start/${id}`, { headers: revisor })
    expect(inicio.ok(), await inicio.text()).toBeTruthy()
  }

  await entrarComo(page, usuario, clave)
  await page.goto(`/review/${ids.incubation_load}`)
  await expect(page.getByText(planta.name).first()).toBeVisible()
  await expect(page.getByText('Cargados: 900')).toBeVisible()
  await expect(page.getByText('Movimientos de Alimento')).toHaveCount(0)
  await capturar(page, '05-revision-cantidades')
  // X-05: la pantalla de revisión no lista adjuntos; el revisor los abre en el detalle.
  await page.goto(`/operations/${ids.incubation_load}`)
  await expect(page.getByText('acta-incubadora.pdf').first()).toBeVisible()
  const ruta = `${API}/operations/${ids.incubation_load}/evidences`
  const bajada = await request.get(`${ruta}/${ids.adjunto}/download`, { headers: revisor })
  expect(bajada.status(), 'el revisor descarga el adjunto').toBe(200)
  const subidaDelRevisor = await request.post(ruta, {
    headers: revisor, multipart: { file: { name: 'x.pdf', mimeType: 'application/pdf', buffer: PDF } },
  })
  expect(subidaDelRevisor.status(), 'revisar no autoriza a adjuntar').toBe(403)

  await page.goto(`/review/${ids.egg_reception_classification}`)
  await expect(page.getByText(/Sucio/).first()).toBeVisible()
  await expect(page.getByText('(dirty)')).toHaveCount(0)

  const fin = await request.post(`${API}/review/complete`, { headers: revisor, data: { event_id: ids.incubation_load } })
  expect(fin.ok(), await fin.text()).toBeTruthy()
})

test('reporte, recarga y nuevo ingreso · los datos siguen', async ({ page }) => {
  await entrar(page, 'admin')
  await page.goto(`/reports/lot/${esc.lotId}`)
  await expect(page.getByText('Granja / Incubadora').first()).toBeVisible()
  const [archivo] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: 'Excel' }).click(),
  ])
  expect(archivo.suggestedFilename()).toMatch(/\.xlsx?$/)
  await capturar(page, '06-reporte-de-lote')

  await page.goto(`/operations/${ids.transfer_to_hatcher}`)
  await expect(page.getByText('Transferidos: 850')).toBeVisible()
  await page.reload()
  await expect(page.getByText('Transferidos: 850')).toBeVisible()

  await page.evaluate(() => { sessionStorage.clear(); localStorage.clear() })
  await entrar(page, 'admin')
  await page.goto(`/operations/${ids.ovoscopy}`)
  await expect(page.getByText('Día de ovoscopía: 10')).toBeVisible()
  await expect(page.getByText(planta.name).or(page.getByText(`HS1-granja`)).first()).toBeVisible()
})

test('filtros · etapa en el servidor, se conservan al volver y el menú los limpia', async ({ page }) => {
  await entrar(page, 'admin')
  await page.goto('/operations')
  const etapa = page.locator('select').first()
  const [pedido] = await Promise.all([
    page.waitForRequest((r) => r.url().includes('/api/v1/operations?') && r.url().includes('stage=hatchery')),
    etapa.selectOption('__stage__hatchery'),
  ])
  expect(pedido.url()).not.toContain('event_type=')
  await page.getByTestId('operation-filter-lot-code').fill(esc.codigo)
  await expect(page.getByText(esc.codigo).first()).toBeVisible()

  await page.getByRole('link', { name: 'Ver detalle' }).first().click()
  await expect(page).toHaveURL(/\/operations\/\d+$/)
  await page.getByTestId('back-navigation').click()
  await expect(etapa).toHaveValue('__stage__hatchery')
  await expect(page.getByTestId('operation-filter-lot-code')).toHaveValue(esc.codigo)
  await expect(page.getByRole('link', { name: 'Ver detalle' }).first()).toBeVisible()
  await capturar(page, '07-historial-filtrado')

  await page.goto('/menu/poultry')
  await expect.poll(() => page.evaluate(
    () => Object.keys(sessionStorage).filter((k) => k.startsWith('ga.filters.')).length,
  )).toBe(0)
  await page.goto('/operations')
  await expect(page.locator('select').first()).toHaveValue('')
})

test('adjunto · un archivo que no es lo que dice se rechaza y el PDF sigue tras salir y entrar', async ({ page, request }) => {
  await entrar(page, 'admin')
  await page.goto(`/operations/${ids.ovoscopy}`)
  const [rechazo] = await Promise.all([
    page.waitForResponse((r) => r.request().method() === 'POST' && r.url().includes('/evidences')),
    page.locator('input[type="file"]').setInputFiles({
      name: 'falso.pdf', mimeType: 'application/pdf', buffer: Buffer.from('<html>no soy un pdf</html>'),
    }),
  ])
  expect(rechazo.status()).toBe(400)
  await expect(page.getByText(/no corresponde a su tipo|error/i).first()).toBeVisible()
  await page.reload()
  await expect(page.getByText('Día de ovoscopía: 10')).toBeVisible()
  await expect(page.getByText('falso.pdf')).toHaveCount(0)

  await page.evaluate(() => { sessionStorage.clear(); localStorage.clear() })
  await entrar(page, 'admin')
  await page.goto(`/operations/${ids.incubation_load}`)
  await expect(page.getByText('acta-incubadora.pdf').first()).toBeVisible()
  const bajada = await request.get(
    `${API}/operations/${ids.incubation_load}/evidences/${ids.adjunto}/download`, { headers: cab })
  expect(bajada.status()).toBe(200)
  expect((await bajada.body()).equals(PDF)).toBeTruthy()
})
