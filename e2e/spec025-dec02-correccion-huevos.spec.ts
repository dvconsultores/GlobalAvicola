/**
 * SPEC 025 · E2E de `DEC-02` (fase 1) — corregir la **cantidad** de las filas de huevos de una
 * recolección de huevos no aprobada (`egg_movements[<id>].quantity`).
 *
 * Lo que se certifica aquí, con la pantalla real de corrección (`/review/<id>/correct`) y con la
 * verdad del servidor leída por API:
 *
 *   a) una recolección con huevos fértiles y sucios se corrige **por la interfaz**: la fila fértil
 *      baja de 100 a 80 con tipo de corrección y motivo, la pantalla avisa y vuelve al detalle, y
 *      el servidor muestra fértiles=80, estado `corrected` y el historial con 100 → 80;
 *   b) con un despacho a granja propia de 70 fértiles, bajar la recolección a 20 responde `400` ·
 *      `BR-02` («saldo de huevos») sin tocar la fila, y bajar a 70 se registra `201` (saldo 0);
 *   c) `RR-43`: un `egg_dispatch` no ofrece filas de huevos en `correctable-fields` y corregir la
 *      cantidad de su fila de huevo responde `400` · `RR-43`;
 *   d) la pantalla de corrección lista las filas de huevos con su etiqueta legible
 *      —«Cantidad de huevos · fila N (Fértil)» y «… (Sucio)»—, nunca con el nombre técnico.
 *
 * Cada caso crea su escenario (lote nuevo y, si hay despacho, granja destino propia) y las fechas
 * salen de `hoy()`: nada se apoya en datos residuales del entorno.
 */
import { expect, test, type APIRequestContext } from '@playwright/test'
import {
  API, cabeceraAdmin, crearEscenario, crearGranjaDestino, hoy, registrar, saldoDeHuevos,
  tipoDeCorreccion, type Escenario,
} from '../test-support/e2e-api'
import { entrar } from '../test-support/auth'

test.describe.configure({ mode: 'serial' })

/** Fértiles y sucios de la recolección de montaje. */
const FERTILES = 100
const SUCIOS = 40
/** Fértiles que despacha el caso del saldo (`b`). */
const DESPACHADOS = 70

/** Mensaje de `RR-43`: fuera de la recolección la cantidad de huevos no se corrige. */
const MENSAJE_RR43 = 'solo se admite en la recolección de huevos'

let cab: { Authorization: string }

test.beforeAll(async ({ request }) => {
  cab = await cabeceraAdmin(request)
})

/** Recolección de huevos del escenario por el alta real; `filas` = [(egg_type, quantity)]. */
async function recolectar(
  request: APIRequestContext, esc: Escenario, filas: Array<[string, number]>,
): Promise<number> {
  const r = await registrar(request, cab, {
    lot_id: esc.lotId, farm_id: esc.farmId, house_id: esc.houseId,
    event_type: 'egg_collection', event_date: hoy(),
    egg_movements: filas.map(([egg_type, quantity]) => ({ egg_type, quantity })),
  })
  expect(r.status(), `recolección de huevos: ${await r.text()}`).toBe(201)
  return (await r.json()).id as number
}

/** Despacho de huevo fértil a una granja destino **propia** (`RR-40` satisfecha). */
async function despachar(
  request: APIRequestContext, esc: Escenario, cantidad: number, granjaDestino: number,
): Promise<number> {
  const r = await registrar(request, cab, {
    lot_id: esc.lotId, farm_id: esc.farmId, house_id: esc.houseId,
    event_type: 'egg_dispatch', event_date: hoy(),
    destination_farm_id: granjaDestino,
    egg_movements: [{ egg_type: 'fertile', quantity: cantidad }],
  })
  expect(r.status(), `despacho de huevos: ${await r.text()}`).toBe(201)
  return (await r.json()).id as number
}

/** Campos que el servidor declara corregibles para ese evento (`S1-CORR-01`). */
async function camposCorregibles(
  request: APIRequestContext, eventId: number,
): Promise<any[]> {
  const r = await request.get(`${API}/corrections/events/${eventId}/correctable-fields`, {
    headers: cab,
  })
  expect(r.status(), `correctable-fields de #${eventId}: ${await r.text()}`).toBe(200)
  return await r.json()
}

/** Las filas de huevos que el selector ofrece: `egg_movements[<id>].quantity`. */
function filasDeHuevo(campos: any[]): any[] {
  return campos.filter((c: any) => String(c.field_name).startsWith('egg_movements['))
}

/** La fila de huevos del tipo pedido, tal como la ofrece el selector. */
async function filaDeHuevo(
  request: APIRequestContext, eventId: number, eggType: string,
): Promise<any> {
  const fila = filasDeHuevo(await camposCorregibles(request, eventId))
    .find((c: any) => c.row_label === eggType)
  expect(fila, `el selector debe ofrecer la fila de huevo '${eggType}'`).toBeTruthy()
  return fila
}

async function detalle(request: APIRequestContext, eventId: number): Promise<any> {
  const r = await request.get(`${API}/operations/${eventId}`, { headers: cab })
  expect(r.status(), `detalle de #${eventId}: ${await r.text()}`).toBe(200)
  return await r.json()
}

/** Cantidad de la fila de huevos del tipo pedido, leída del detalle del evento. */
async function cantidadDeHuevo(
  request: APIRequestContext, eventId: number, eggType: string,
): Promise<number> {
  const filas = (await detalle(request, eventId)).egg_movements ?? []
  const fila = filas.find((em: any) => em.egg_type === eggType)
  expect(fila, `el evento #${eventId} debe tener una fila '${eggType}'`).toBeTruthy()
  return fila.quantity as number
}

/** Historial de correcciones del evento. */
async function historial(request: APIRequestContext, eventId: number): Promise<any[]> {
  const r = await request.get(`${API}/corrections/event/${eventId}`, { headers: cab })
  expect(r.status(), `historial de #${eventId}: ${await r.text()}`).toBe(200)
  return await r.json()
}

/** Cuerpo de corrección de una fila de huevos; el tipo lo resuelve `tipoDeCorreccion`. */
async function cuerpoDeCorreccion(
  request: APIRequestContext, eventId: number, fieldName: string, valor: number,
  motivo: string,
) {
  return {
    event_id: eventId,
    field_name: fieldName,
    corrected_value: String(valor),
    correction_type_id: await tipoDeCorreccion(request, cab),
    reason: motivo,
  }
}

test('E2E-DEC02-01 · la cantidad de la fila fértil se corrige por la pantalla, se escribe y deja historial', async ({
  request, page,
}) => {
  const esc = await crearEscenario(request, cab, 'P25A', 'breeder')
  const evento = await recolectar(request, esc, [['fertile', FERTILES], ['dirty', SUCIOS]])
  const filaFertil = await filaDeHuevo(request, evento, 'fertile')
  const tipo = await tipoDeCorreccion(request, cab)

  // ── la interfaz, como la usa un supervisor ──
  await entrar(page, 'admin')
  await page.goto(`/review/${evento}/correct`)
  const selector = page.locator('form select').first()
  await expect(selector, 'el formulario ofrece el selector de campo').toBeVisible({
    timeout: 20_000,
  })
  await selector.selectOption(String(filaFertil.field_name))

  const original = page.getByTestId('correction-original')
  await expect(original, 'el original es la cantidad que registró el operador').toHaveValue('100')

  await page.getByTestId('correction-corrected').fill('80')
  await page.getByTestId('correction-type').selectOption(String(tipo))
  await page.getByPlaceholder(/Explica por qué/).fill('Recuento físico: eran 80 fértiles y no 100')
  await page.getByRole('button', { name: /Guardar Corrección/ }).click()

  await expect(
    page.locator('[data-testid="toast-container"]'), 'la pantalla avisa que la corrección se guardó',
  ).toContainText('Corrección guardada exitosamente', { timeout: 20_000 })
  await expect(page, 'tras guardar se vuelve al detalle de revisión').toHaveURL(
    new RegExp(`/review/${evento}$`), { timeout: 20_000 },
  )

  // ── la verdad del servidor ──
  const despues = await detalle(request, evento)
  expect(despues.status, 'corregir no es aprobar (RR-01)').toBe('corrected')
  expect(await cantidadDeHuevo(request, evento, 'fertile'), 'la fila fértil queda en 80').toBe(80)
  expect(await cantidadDeHuevo(request, evento, 'dirty'), 'la fila sucia queda intacta').toBe(SUCIOS)

  const registros = await historial(request, evento)
  expect(registros.length, 'la corrección deja un único registro').toBe(1)
  const log = registros[0]
  expect(log.field_name, 'el registro identifica la fila corregida').toBe(filaFertil.field_name)
  expect(String(log.original_value), 'el historial conserva el original').toBe('100')
  expect(String(log.corrected_value), 'el historial guarda el valor corregido').toBe('80')
})

test('E2E-DEC02-02 · bajar la recolección por debajo de lo despachado es BR-02 y hasta el saldo exacto se admite', async ({
  request,
}) => {
  const esc = await crearEscenario(request, cab, 'P25B', 'breeder')
  const recoleccion = await recolectar(request, esc, [['fertile', FERTILES]])
  const granjaDestino = await crearGranjaDestino(request, cab, 'P25')
  await despachar(request, esc, DESPACHADOS, granjaDestino)
  expect(await saldoDeHuevos(request, cab, esc.lotId), 'saldo tras el despacho').toBe(
    FERTILES - DESPACHADOS,
  )

  const filaFertil = await filaDeHuevo(request, recoleccion, 'fertile')
  const corregir = async (valor: number) => request.post(`${API}/corrections`, {
    headers: cab,
    data: await cuerpoDeCorreccion(
      request, recoleccion, filaFertil.field_name, valor, 'Recuento físico de la recolección',
    ),
  })

  // Bajar a 20 deja el saldo fértil del lote en negativo: `BR-02`, fila intacta.
  const demasiadoBajo = await corregir(20)
  const textoBajo = await demasiadoBajo.text()
  expect(demasiadoBajo.status(), textoBajo).toBe(400)
  const cuerpo = JSON.parse(textoBajo)
  expect(cuerpo.rule, 'la regla que decide es BR-02').toBe('BR-02')
  expect(String(cuerpo.detail), 'el mensaje se lee junto al saldo').toContain('saldo de huevos')
  expect(await cantidadDeHuevo(request, recoleccion, 'fertile'), 'la fila no se tocó').toBe(FERTILES)
  expect((await detalle(request, recoleccion)).status, 'el evento no cambió').toBe('registered')
  expect(await historial(request, recoleccion), 'un rechazo no deja registro').toEqual([])

  // Bajar hasta el saldo exactamente cero (100 → 70 con 70 despachados) sí se admite.
  const exacto = await corregir(70)
  expect(exacto.status(), await exacto.text()).toBe(201)
  expect(await cantidadDeHuevo(request, recoleccion, 'fertile')).toBe(70)
  expect(await saldoDeHuevos(request, cab, esc.lotId), 'saldo exacto 0').toBe(0)
})

test('E2E-DEC02-03 · el despacho de huevos no ofrece filas de huevos y su cantidad se rechaza con RR-43', async ({
  request,
}) => {
  const esc = await crearEscenario(request, cab, 'P25C', 'breeder')
  // La recolección solo aporta el huevo fértil que el despacho consume (su saldo).
  await recolectar(request, esc, [['fertile', FERTILES], ['dirty', SUCIOS]])

  const granjaDestino = await crearGranjaDestino(request, cab, 'P25')
  const despacho = await despachar(request, esc, DESPACHADOS, granjaDestino)

  // (1) El selector del despacho NO ofrece filas de huevos (`DEC-02` fase 1 · `RR-43`).
  const camposDelDespacho = await camposCorregibles(request, despacho)
  expect(filasDeHuevo(camposDelDespacho), 'un despacho no lista filas de huevos en el selector')
    .toEqual([])
  expect(camposDelDespacho.length, 'el selector sigue ofreciendo los campos del evento')
    .toBeGreaterThan(0)

  // (2) `RR-43` se evalúa por el TIPO de evento, no por la existencia de la fila: se pide la
  // cantidad de una fila de huevos que no existe y el rechazo es igualmente `RR-43` (no se
  // degrada a «no es corregible»). Así el caso no depende de adivinar el id que la base asignó
  // a la fila del despacho.
  const intento = await request.post(`${API}/corrections`, {
    headers: cab,
    data: await cuerpoDeCorreccion(
      request, despacho, 'egg_movements[999999].quantity', 50,
      'Intento de corregir la cantidad de un despacho de huevos',
    ),
  })

  const texto = await intento.text()
  expect(intento.status(), texto).toBe(400)
  const cuerpo = JSON.parse(texto)
  expect(cuerpo.rule, 'la regla que decide es RR-43').toBe('RR-43')
  expect(String(cuerpo.detail), 'el mensaje dice dónde sí se admite').toContain(MENSAJE_RR43)

  // El rechazo no mueve el despacho ni deja registro.
  expect(await cantidadDeHuevo(request, despacho, 'fertile'), 'el despacho queda intacto').toBe(
    DESPACHADOS,
  )
  expect((await detalle(request, despacho)).status).toBe('registered')
  expect(await historial(request, despacho), 'un rechazo no deja registro').toEqual([])
})

test('E2E-DEC02-04 · la pantalla de corrección rotula las filas de huevos por su tipo', async ({
  request, page,
}) => {
  const esc = await crearEscenario(request, cab, 'P25D', 'breeder')
  const evento = await recolectar(request, esc, [['fertile', FERTILES], ['dirty', SUCIOS]])
  const filaFertil = await filaDeHuevo(request, evento, 'fertile')
  const filaSucio = await filaDeHuevo(request, evento, 'dirty')

  await entrar(page, 'admin')
  await page.goto(`/review/${evento}/correct`)
  const selector = page.locator('form select').first()
  await expect(selector, 'el formulario ofrece el selector de campo').toBeVisible({
    timeout: 20_000,
  })

  const opciones = await selector.locator('option').allTextContents()
  // `DEC-02`: en `egg_movements` la fila es el TIPO de huevo, no el sexo.
  expect(opciones, 'la fila fértil se rotula por su tipo').toContain(
    `Cantidad de huevos · fila ${filaFertil.row_id} (Fértil)`,
  )
  expect(opciones, 'la fila sucia se rotula por su tipo').toContain(
    `Cantidad de huevos · fila ${filaSucio.row_id} (Sucio)`,
  )
  expect(
    opciones.filter(o => /^Cantidad de huevos · fila \d+ \((Fértil|Sucio)\)$/.test(o)).length,
    `las dos filas de huevos del selector: ${opciones.join(' | ')}`,
  ).toBeGreaterThanOrEqual(2)
  expect(
    opciones.some(o => o.includes('egg_movements[')),
    'el selector nunca muestra el nombre técnico de la fila',
  ).toBe(false)
})
