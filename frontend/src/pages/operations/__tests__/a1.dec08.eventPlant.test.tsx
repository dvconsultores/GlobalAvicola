/**
 * `A1` · `DEC-08` / `DEC-13` (ratificadas el 23-12-2026) · `RR-38` — la planta del evento es la
 * planta del lote de incubadora.
 *
 * Decisión ratificada: el evento de incubadora de un lote con planta (`lots.hatchery_id`) opera
 * en **su** planta; si la planta elegida o la que declara (o hereda de su máquina, `DEC-04`) una
 * fila de `hatchery_params` es otra, el servidor responde 400 con el mensaje
 * «La planta del evento no coincide con la planta del lote». `egg_reception_hatchery` y
 * `chick_dispatch` de un lote con planta no exigen granja ni galpón; los demás eventos y los
 * lotes sin planta no cambian.
 *
 * Aquí se prueba el espejo en el asistente:
 *
 *   · `errorDePlantaDelLote` (función pura) devuelve la clave i18n o `null`;
 *   · al elegir un lote con planta, el selector de planta queda fijado a la del lote y deshabilitado;
 *   · el envío se corta en cliente —sin petición— cuando la máquina elegida es de otra planta;
 *   · la recepción de huevos de un lote con planta viaja sin granja ni galpón inventados.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

const get = vi.fn()
const post = vi.fn()
vi.mock('../../../services/api', () => ({
  default: {
    get: (...a: any[]) => get(...a),
    post: (...a: any[]) => post(...a),
    put: vi.fn(), patch: vi.fn(), delete: vi.fn(),
  },
}))
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string, f?: any) => (typeof f === 'string' ? f : k) }),
}))

import OperationFormPage from '../OperationFormPage'
import { ToastProvider } from '../../../components/Toast'
import { errorDePlantaDelLote } from '../operationPayload'

/** Lote de incubadora CON planta (`DEC-08`/`DEC-13`): su ubicación operativa es esa planta. */
const LOTE_HAT = {
  id: 31, lot_code: 'L-HAT-DEC08', bird_type: 'hatchery', hatchery_id: 1, status: 'active',
}
/** Lote de incubadora anterior a la decisión: sin planta (sigue legible y sin planta fijada). */
const LOTE_HAT_SIN_PLANTA = {
  id: 32, lot_code: 'L-HAT-SIN-PLANTA', bird_type: 'hatchery', status: 'active',
}
const PLANTA_NORTE = { id: 1, name: 'Planta Norte', code: 'PN' }
const PLANTA_SUR = { id: 2, name: 'Planta Sur', code: 'PS' }
const INCUBADORA_NORTE = { id: 11, name: 'Incubadora Norte', code: 'INC-N', hatchery_id: 1 }
const INCUBADORA_SUR = { id: 13, name: 'Incubadora Sur', code: 'INC-S', hatchery_id: 2 }
const NACEDORA_NORTE = { id: 21, name: 'Nacedora Norte', code: 'NAC-N', hatchery_id: 1 }

if (!window.matchMedia) {
  // @ts-expect-error polyfill de prueba
  window.matchMedia = (q: string) => ({
    matches: false, media: q, onchange: null,
    addEventListener: () => {}, removeEventListener: () => {},
    addListener: () => {}, removeListener: () => {}, dispatchEvent: () => false,
  })
}
if (!Element.prototype.scrollIntoView) Element.prototype.scrollIntoView = () => {}

beforeEach(() => {
  vi.clearAllMocks()
  get.mockImplementation((url: string) => {
    if (url.startsWith('/lots')) return Promise.resolve({ data: [LOTE_HAT, LOTE_HAT_SIN_PLANTA] })
    if (url.startsWith('/masters/farms')) return Promise.resolve({ data: [] })
    if (url.startsWith('/masters/houses')) return Promise.resolve({ data: [] })
    if (url.startsWith('/masters/hatcheries')) return Promise.resolve({ data: [PLANTA_NORTE, PLANTA_SUR] })
    if (url.startsWith('/masters/incubators')) return Promise.resolve({ data: [INCUBADORA_NORTE, INCUBADORA_SUR] })
    if (url.startsWith('/masters/hatchers')) return Promise.resolve({ data: [NACEDORA_NORTE] })
    if (url.startsWith('/masters/transports')) return Promise.resolve({ data: [{ id: 1, name: 'Camión', plate: 'ABC-123' }] })
    if (url.startsWith('/sap/references')) return Promise.resolve({ data: { references: [] } })
    return Promise.resolve({ data: [] })
  })
  post.mockResolvedValue({ data: { id: 999 } })
})

// ══════════════════════════════════════════════════════════════════════════════
//  `RR-38` — función pura (espejo del servidor)
// ══════════════════════════════════════════════════════════════════════════════

describe('DEC-08 · errorDePlantaDelLote (puro)', () => {
  it('DEC08-F10 · lote sin planta ⇒ sin error (nada que contrastar)', () => {
    expect(errorDePlantaDelLote({
      lote: { hatchery_id: null },
      plantaSeleccionada: 2,
      filas: [{ hatchery_id: 2, incubator_id: 13 }],
    })).toBeNull()
    expect(errorDePlantaDelLote({ lote: {}, plantaSeleccionada: 9, filas: [] })).toBeNull()
    expect(errorDePlantaDelLote({ lote: null, plantaSeleccionada: 9 })).toBeNull()
    expect(errorDePlantaDelLote(null)).toBeNull()
    expect(errorDePlantaDelLote(undefined)).toBeNull()
  })

  it('DEC08-F11 · planta del evento igual a la del lote ⇒ sin error; sin planta ni filas ⇒ sin error', () => {
    expect(errorDePlantaDelLote({
      lote: { hatchery_id: 1 },
      plantaSeleccionada: 1,
      filas: [{ hatchery_id: 1, incubator_id: 11 }],
    })).toBeNull()
    expect(errorDePlantaDelLote({
      lote: { hatchery_id: 1 },
      plantaSeleccionada: null,
      filas: [],
    })).toBeNull()
    expect(errorDePlantaDelLote({ lote: { hatchery_id: 1 }, plantaSeleccionada: 1 })).toBeNull()
  })

  it('DEC08-F12 · planta elegida distinta de la del lote ⇒ clave del mensaje ratificado', () => {
    expect(errorDePlantaDelLote({
      lote: { hatchery_id: 1 },
      plantaSeleccionada: 2,
      filas: [],
    })).toBe('operations.plantMismatchLot')
    // También una fila que declara otra planta, aunque la planta elegida coincida.
    expect(errorDePlantaDelLote({
      lote: { hatchery_id: 1 },
      plantaSeleccionada: 1,
      filas: [{ hatchery_id: 2, incubator_id: 13 }],
    })).toBe('operations.plantMismatchLot')
  })

  it('DEC08-F13 · la fila que omite su planta hereda la de su máquina (DEC-04)', () => {
    const maquinas = [INCUBADORA_NORTE, INCUBADORA_SUR, NACEDORA_NORTE]
    expect(errorDePlantaDelLote({
      lote: { hatchery_id: 1 },
      plantaSeleccionada: 1,
      filas: [{ incubator_id: 11, quantity_loaded: 500 }],
      maquinas,
    })).toBeNull()
    expect(errorDePlantaDelLote({
      lote: { hatchery_id: 1 },
      plantaSeleccionada: 1,
      filas: [{ incubator_id: 13, quantity_loaded: 500 }],
      maquinas,
    })).toBe('operations.plantMismatchLot')
    // La fila que SÍ declara su planta manda sobre la de su máquina.
    expect(errorDePlantaDelLote({
      lote: { hatchery_id: 1 },
      plantaSeleccionada: 1,
      filas: [{ hatchery_id: 1, incubator_id: 13 }],
      maquinas,
    })).toBeNull()
  })
})

// ══════════════════════════════════════════════════════════════════════════════
//  i18n del mensaje ratificado
// ══════════════════════════════════════════════════════════════════════════════

describe('DEC-08 · mensaje ratificado en español e inglés', () => {
  it('DEC08-F13b · la clave existe en es y en; el texto en español es el ratificado (RR-38)', () => {
    for (const idioma of ['es', 'en']) {
      const ruta = resolve(__dirname, `../../../../public/locales/${idioma}/translation.json`)
      const dict = JSON.parse(readFileSync(ruta, 'utf8'))
      expect(dict.operations?.plantMismatchLot, `${idioma}.operations.plantMismatchLot`).toBeTruthy()
      expect(dict.lots?.hatchery, `${idioma}.lots.hatchery`).toBeTruthy()
    }
    const es = JSON.parse(readFileSync(
      resolve(__dirname, '../../../../public/locales/es/translation.json'), 'utf8'))
    expect(es.operations.plantMismatchLot).toBe(
      'La planta del evento no coincide con la planta del lote')
  })
})

// ══════════════════════════════════════════════════════════════════════════════
//  Asistente real (jsdom)
// ══════════════════════════════════════════════════════════════════════════════

const montar = () => render(
  <MemoryRouter initialEntries={['/operations/new']}>
    <ToastProvider><OperationFormPage /></ToastProvider>
  </MemoryRouter>)

const porNombre = (nombre: string) =>
  document.querySelector(`[name="${nombre}"]`) as HTMLElement | null
const cambio = (nombre: string, valor: string) => {
  const el = porNombre(nombre)
  expect(el, `campo ${nombre}`).toBeTruthy()
  fireEvent.change(el!, { target: { value: valor } })
}

const elegirEnSelector = async (boton: RegExp, opcion: RegExp) => {
  const botones = await screen.findAllByRole('button', { name: boton })
  fireEvent.click(botones[0])
  const opciones = await screen.findAllByRole('button', { name: opcion })
  fireEvent.click(opciones[0])
}

/**
 * La planta y la máquina comparten placeholder («Seleccionar incubadora…»): cuando la planta
 * sigue sin elegir, el selector de máquina es el ÚLTIMO de los que coinciden.
 */
const elegirMaquina = async (boton: RegExp, opcion: RegExp) => {
  const botones = await screen.findAllByRole('button', { name: boton })
  fireEvent.click(botones[botones.length - 1])
  const opciones = await screen.findAllByRole('button', { name: opcion })
  fireEvent.click(opciones[0])
}

const abrirEvento = async (etapa: RegExp, evento: RegExp) => {
  fireEvent.click(await screen.findByRole('button', { name: etapa }))
  fireEvent.click(await screen.findByRole('button', { name: evento }))
}

const guardar = async () => {
  fireEvent.click(await screen.findByRole('button', { name: /common\.save/ }))
  await waitFor(() => expect(post).toHaveBeenCalled())
  const llamada = post.mock.calls.find((c) => c[0] === '/operations')
  expect(llamada, 'POST /operations').toBeTruthy()
  return llamada![1]
}

const intentarGuardarYVerMensaje = async (clave: string) => {
  fireEvent.click(await screen.findByRole('button', { name: /common\.save/ }))
  await waitFor(() => expect(screen.getByText(clave)).toBeTruthy())
  expect(post).not.toHaveBeenCalled()
}

describe('DEC-08 · la planta del evento es la planta del lote', () => {
  it('DEC08-F14 · al elegir un lote con planta, el selector de planta queda fijado y deshabilitado', async () => {
    montar()
    await abrirEvento(/^Incubadora/, /egg_reception_hatchery/)
    await elegirEnSelector(/Seleccionar lote/, /L-HAT-DEC08/)

    // La planta del evento es la del lote: se muestra y no se puede cambiar.
    const botonPlanta = await screen.findByRole('button', { name: /Planta Norte/ })
    await waitFor(() => expect((botonPlanta as HTMLButtonElement).disabled).toBe(true))
    expect(screen.queryByRole('button', { name: /Seleccionar incubadora/ }), 'selector ya fijado').toBeNull()
  })

  it('DEC08-F14b · un lote sin planta conserva el selector de planta libre (comportamiento actual)', async () => {
    montar()
    await abrirEvento(/^Incubadora/, /egg_reception_hatchery/)
    await elegirEnSelector(/Seleccionar lote/, /L-HAT-SIN-PLANTA/)

    const botonPlanta = await screen.findByRole('button', { name: /Seleccionar incubadora/ })
    expect((botonPlanta as HTMLButtonElement).disabled).toBe(false)
  })

  it('DEC08-F15 · máquina de otra planta ⇒ bloqueado en cliente con el mensaje y sin POST', async () => {
    montar()
    await abrirEvento(/^Incubadora/, /incubation_load/)
    // Sin planta elegida todavía se listan las máquinas de todas las plantas: se elige la Sur.
    cambio('hatchery_params.0.quantity_loaded', '500')
    await elegirMaquina(/Seleccionar incubadora/, /Incubadora Sur/)
    // El lote de planta Norte fija la planta del evento en Norte: la máquina ya no concuerda.
    await elegirEnSelector(/Seleccionar lote/, /L-HAT-DEC08/)

    await intentarGuardarYVerMensaje('operations.plantMismatchLot')
  })

  it('DEC08-F15b · máquina de la planta del lote ⇒ el POST viaja con su hatchery_id', async () => {
    montar()
    await abrirEvento(/^Incubadora/, /incubation_load/)
    cambio('hatchery_params.0.quantity_loaded', '500')
    await elegirEnSelector(/Seleccionar lote/, /L-HAT-DEC08/)
    await elegirEnSelector(/Seleccionar incubadora/, /Incubadora Norte/)

    const payload = await guardar()
    expect(payload.hatchery_params[0].incubator_id).toBe(11)
    expect(payload.hatchery_params[0].hatchery_id).toBe(1)
  })

  it('DEC08-F15c · lote sin planta: la máquina de cualquier planta sigue enviándose', async () => {
    montar()
    await abrirEvento(/^Incubadora/, /incubation_load/)
    cambio('hatchery_params.0.quantity_loaded', '500')
    await elegirEnSelector(/Seleccionar lote/, /L-HAT-SIN-PLANTA/)
    await elegirMaquina(/Seleccionar incubadora/, /Incubadora Sur/)

    const payload = await guardar()
    expect(payload.hatchery_params[0].incubator_id).toBe(13)
  })

  it('DEC08-F16 · recepción de huevos de un lote con planta viaja sin granja ni galpón inventados', async () => {
    montar()
    await abrirEvento(/^Incubadora/, /egg_reception_hatchery/)
    cambio('egg_storage_records.0.eggs_received', '1200')
    await elegirEnSelector(/Seleccionar lote/, /L-HAT-DEC08/)

    const payload = await guardar()
    // El lote no declara granja/galpón: la ubicación del evento queda ausente, no inventada.
    expect(payload.farm_id).toBeUndefined()
    expect(payload.house_id).toBeUndefined()
    expect(payload.lot_id).toBe(31)
    expect(JSON.stringify(payload)).not.toContain('"farm_id"')
    expect(JSON.stringify(payload)).not.toContain('"house_id"')
  })
})
