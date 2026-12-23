/**
 * UAT `GA-UAT-HATCHERY-S1` · `SPEC 021` A3, B1..B4, B6, B7 — formulario de incubadora.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'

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

const LOTE_HAT = { id: 30, lot_code: 'L-HAT-HS1', bird_type: 'hatchery', farm_id: 1, house_id: 80, status: 'active' }
const PLANTA = { id: 1, name: 'Planta Incubadora', code: 'PI', farm_id: 1 }
// `DEC-04` (`RR-37`): la carga de incubación exige la incubadora de la planta.
const INCUBADORA = { id: 1, name: 'Incubadora Uno', code: 'INC-1', hatchery_id: 1 }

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
    if (url.startsWith('/lots')) return Promise.resolve({ data: [LOTE_HAT] })
    if (url.startsWith('/masters/farms')) return Promise.resolve({ data: [PLANTA] })
    if (url.startsWith('/masters/houses')) return Promise.resolve({ data: [{ id: 80, name: 'G80', farm_id: 1 }] })
    if (url.startsWith('/masters/hatcheries')) return Promise.resolve({ data: [PLANTA] })
    if (url.startsWith('/masters/incubators')) return Promise.resolve({ data: [INCUBADORA] })
    if (url.startsWith('/sap/references')) return Promise.resolve({ data: { references: [] } })
    return Promise.resolve({ data: [] })
  })
  post.mockResolvedValue({ data: { id: 999 } })
})

const montar = () => render(
  <MemoryRouter initialEntries={['/operations/new']}>
    <ToastProvider><OperationFormPage /></ToastProvider>
  </MemoryRouter>)

const cambio = (nombre: string, valor: string) => {
  const el = document.querySelector(`[name="${nombre}"]`) as HTMLElement | null
  expect(el, `campo ${nombre}`).toBeTruthy()
  fireEvent.change(el!, { target: { value: valor } })
}

const abrir = async (evento: RegExp, conLote = true, conMaquina = false) => {
  montar()
  fireEvent.click(await screen.findByRole('button', { name: /Incubadora/ }))
  fireEvent.click(await screen.findByRole('button', { name: evento }))
  // `DEC-04` (`RR-37`): la carga de incubación exige la incubadora de la planta; elegir la
  // planta limpia el lote (`HAT-S2-05`), así que la planta se elige ANTES del lote.
  if (conMaquina) {
    fireEvent.click((await screen.findAllByRole('button', { name: /Seleccionar incubadora/ }))[0])
    fireEvent.click((await screen.findAllByRole('button', { name: /Planta Incubadora/ }))[0])
    fireEvent.click(await screen.findByRole('button', { name: /Seleccionar incubadora/ }))
    fireEvent.click(await screen.findByRole('button', { name: /Incubadora Uno/ }))
  }
  if (!conLote) return
  fireEvent.click((await screen.findAllByRole('button', { name: /Seleccionar lote/ }))[0])
  fireEvent.click((await screen.findAllByRole('button', { name: /L-HAT-HS1/ }))[0])
}

const boton = async () => screen.findByRole('button', { name: /common\.save/ })

const enviar = async () => {
  fireEvent.click(await boton())
  await waitFor(() => expect(post).toHaveBeenCalled())
  return post.mock.calls.find((c) => c[0] === '/operations')![1]
}

const sinEnvio = async (clave: string) => {
  fireEvent.click(await boton())
  await waitFor(() => expect(screen.getByText(clave)).toBeTruthy())
  expect(post).not.toHaveBeenCalled()
}

describe('GA-UAT-HATCHERY-S1 · formulario de incubadora', () => {
  it('A3 · la carga de incubación guarda la granja del lote y una clave de envío', async () => {
    await abrir(/incubation_load/, true, true)
    cambio('hatchery_params.0.quantity_loaded', '500')
    const payload = await enviar()
    expect(payload.farm_id).toBe(1)
    expect(payload.house_id).toBe(80)
    expect(typeof payload.idempotency_key).toBe('string')
    expect(payload.idempotency_key.length).toBeGreaterThan(8)
  })

  it('B7 · tras guardar, el botón no vuelve a enviar', async () => {
    await abrir(/incubation_load/, true, true)
    cambio('hatchery_params.0.quantity_loaded', '500')
    await enviar()
    const submit = document.querySelector('button[type="submit"]') as HTMLButtonElement
    expect(submit.disabled).toBe(true)
    fireEvent.click(submit)
    await new Promise((r) => setTimeout(r, 50))
    expect(post).toHaveBeenCalledTimes(1)
  })

  it('B6 · el día de ovoscopia se guarda', async () => {
    await abrir(/ovoscopy/)
    cambio('extra_data.candling_day', '10')
    cambio('egg_movements.0.quantity', '5')
    const payload = await enviar()
    expect(payload.extra_data.candling_day).toBe(10)
  })

  it('B2 · recepción sin cantidad no se envía', async () => {
    await abrir(/egg_reception_hatchery/)
    await sinEnvio('operations.eggsReceivedRequired')
  })

  it('B3 · clasificación vacía no se envía', async () => {
    await abrir(/egg_reception_classification/)
    await sinEnvio('operations.eggClassRequired')
  })

  it('B3 · ovoscopia vacía no se envía', async () => {
    await abrir(/ovoscopy/)
    await sinEnvio('operations.eggClassRequired')
  })

  it('B4 · transferencia sin cantidad no se envía', async () => {
    await abrir(/transfer_to_hatcher/)
    await sinEnvio('operations.transferQuantityRequired')
  })

  it('B1 · inspección de incubadora sin contenido no se envía', async () => {
    await abrir(/hatchery_inspection/, false)
    await sinEnvio('operations.inspectionContentRequired')
  })
})

describe('GA-UAT-HATCHERY-S1 · cierre 02 · nada se arrastra de otra operación', () => {
  const SIN_GRANJA = { id: 31, lot_code: 'L-HAT-SIN', bird_type: 'hatchery', status: 'active' }
  const REPRO = { id: 40, lot_code: 'L-REPRO', bird_type: 'breeder', farm_id: 7, house_id: 90, status: 'active' }
  const GRANJA_X = { id: 7, name: 'Granja X', code: 'GX' }

  beforeEach(() => {
    get.mockImplementation((url: string) => {
      if (url.startsWith('/lots')) return Promise.resolve({ data: [SIN_GRANJA, REPRO] })
      if (url.startsWith('/masters/farms')) return Promise.resolve({ data: [GRANJA_X] })
      if (url.startsWith('/masters/hatcheries')) return Promise.resolve({ data: [PLANTA] })
      if (url.startsWith('/masters/incubators')) return Promise.resolve({ data: [INCUBADORA] })
      if (url.startsWith('/sap/references')) return Promise.resolve({ data: { references: [] } })
      return Promise.resolve({ data: [] })
    })
  })

  const pulsar = async (nombre: RegExp) =>
    fireEvent.click((await screen.findAllByRole('button', { name: nombre }))[0])
  const volverAlProceso = () => pulsar(/process\.step1|1 · Proceso/)
  const aguaEnReproductoras = async () => {
    await pulsar(/Reproductora/)
    await pulsar(/water_consumption/)
  }
  const cargaDeIncubacion = async () => {
    await pulsar(/^Incubadora/)
    await pulsar(/incubation_load/)
    // `DEC-04` (`RR-37`): la carga exige la incubadora de la planta; elegir la planta limpia el
    // lote (`HAT-S2-05`), así que la planta y la máquina se eligen antes del lote.
    await pulsar(/Seleccionar incubadora/)
    await pulsar(/Planta Incubadora/)
    await pulsar(/Seleccionar incubadora/)
    await pulsar(/Incubadora Uno/)
  }
  const elegirLote = async (codigo: RegExp) => {
    await pulsar(/Seleccionar lote/)
    await pulsar(codigo)
  }
  const enviosDe = () => post.mock.calls.filter((c) => c[0] === '/operations').map((c) => c[1])

  it('la granja elegida en otra operación no viaja en una de incubación', async () => {
    montar()
    await aguaEnReproductoras()
    await pulsar(/Seleccionar granja/)
    await pulsar(/Granja X/)
    await volverAlProceso()
    await cargaDeIncubacion()
    await elegirLote(/L-HAT-SIN/)
    cambio('hatchery_params.0.quantity_loaded', '500')
    const payload = await enviar()
    expect(payload.farm_id).toBeUndefined()
  })

  it('tampoco viaja en la recepción de huevos, que deriva su ubicación del lote', async () => {
    montar()
    await aguaEnReproductoras()
    await pulsar(/Seleccionar granja/)
    await pulsar(/Granja X/)
    await volverAlProceso()
    await pulsar(/^Incubadora/)
    await pulsar(/egg_reception_hatchery/)
    await elegirLote(/L-HAT-SIN/)
    cambio('egg_storage_records.0.eggs_received', '100')
    const payload = await enviar()
    expect(payload.farm_id).toBeUndefined()
  })

  it('la incubadora elegida en otra operación no viaja en una de granja', async () => {
    montar()
    // La planta y la incubadora de la carga ya se eligen dentro de `cargaDeIncubacion`.
    await cargaDeIncubacion()
    await volverAlProceso()
    await aguaEnReproductoras()
    await elegirLote(/L-REPRO/)
    cambio('water_liters', '100')
    const payload = await enviar()
    expect(JSON.stringify(payload.hatchery_params ?? [])).not.toContain('hatchery_id')
  })

  it('el reintento idéntico repite la clave; si cambian los datos, la clave es otra', async () => {
    post.mockRejectedValueOnce(new Error('sin respuesta'))
    post.mockRejectedValueOnce(new Error('sin respuesta'))
    montar()
    await cargaDeIncubacion()
    await elegirLote(/L-HAT-SIN/)
    cambio('hatchery_params.0.quantity_loaded', '500')
    const guardar = async (veces: number) => {
      const b = await boton()
      await waitFor(() => expect((b as HTMLButtonElement).disabled).toBe(false))
      fireEvent.click(b)
      await waitFor(() => expect(enviosDe()).toHaveLength(veces))
    }
    await guardar(1)
    await guardar(2)
    cambio('hatchery_params.0.quantity_loaded', '600')
    await guardar(3)
    const [primero, reintento, corregido] = enviosDe()
    expect(reintento.idempotency_key).toBe(primero.idempotency_key)
    expect(corregido.idempotency_key).not.toBe(primero.idempotency_key)
  })
})
