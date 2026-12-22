/**
 * `HAT-S2-05` — el selector de máquina (incubadora/nacedora) de las operaciones de
 * Incubadora debe listar SOLO las máquinas de la planta elegida y limpiar la máquina
 * elegida cuando deja de pertenecer a la planta seleccionada.
 *
 * (a) pruebas puras de `maquinasDeLaPlanta` / `maquinaCompatible`
 * (b) una prueba de integración sobre `OperationFormPage` en `incubation_load`
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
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
// `HAT-S2-05`: el mock devuelve la CLAVE de i18n para distinguir sin ambigüedad el selector
// de planta (`operations.selectHatchery`) del selector de máquina (`operations.selectIncubator`).
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string) => k }),
}))

import OperationFormPage from '../OperationFormPage'
import { ToastProvider } from '../../../components/Toast'
import { maquinasDeLaPlanta, maquinaCompatible } from '../hatcheryMachines'

if (!window.matchMedia) {
  // @ts-expect-error polyfill de prueba
  window.matchMedia = (q: string) => ({
    matches: false, media: q, onchange: null,
    addEventListener: () => {}, removeEventListener: () => {},
    addListener: () => {}, removeListener: () => {}, dispatchEvent: () => false,
  })
}
if (!Element.prototype.scrollIntoView) Element.prototype.scrollIntoView = () => {}

// ============================================================
// (a) Funciones puras
// ============================================================
const MAQUINAS = [
  { id: 11, name: 'Incubadora Uno', code: 'INC-1', hatchery_id: 1 },
  { id: 12, name: 'Incubadora Dos', code: 'INC-2', hatchery_id: 1 },
  { id: 13, name: 'Incubadora Tres', code: 'INC-3', hatchery_id: 2 },
]

describe('HAT-S2-05 · máquinas de la planta (puro)', () => {
  it('sin planta elegida devuelve todas las máquinas (no inventa criterio)', () => {
    expect(maquinasDeLaPlanta(MAQUINAS, null)).toHaveLength(3)
    expect(maquinasDeLaPlanta(MAQUINAS, undefined)).toHaveLength(3)
  })

  it('con planta elegida devuelve solo las máquinas de esa planta', () => {
    expect(maquinasDeLaPlanta(MAQUINAS, 1).map((m) => m.id)).toEqual([11, 12])
    expect(maquinasDeLaPlanta(MAQUINAS, 2).map((m) => m.id)).toEqual([13])
    expect(maquinasDeLaPlanta(MAQUINAS, 99)).toEqual([])
  })

  it('ignora las máquinas sin planta cuando hay una planta elegida', () => {
    const mezcla = [...MAQUINAS, { id: 14, name: 'Sin planta', hatchery_id: null }]
    expect(maquinasDeLaPlanta(mezcla, 1).map((m) => m.id)).toEqual([11, 12])
  })

  it('maquinaCompatible: sin máquina o sin planta no hay nada que limpiar', () => {
    expect(maquinaCompatible(undefined, MAQUINAS, 1)).toBe(true)
    expect(maquinaCompatible(null, MAQUINAS, 1)).toBe(true)
    expect(maquinaCompatible('', MAQUINAS, 1)).toBe(true)
    expect(maquinaCompatible(13, MAQUINAS, null)).toBe(true)
    expect(maquinaCompatible(13, MAQUINAS, undefined)).toBe(true)
  })

  it('maquinaCompatible: acepta la máquina de la planta elegida', () => {
    expect(maquinaCompatible(11, MAQUINAS, 1)).toBe(true)
    expect(maquinaCompatible(13, MAQUINAS, 2)).toBe(true)
  })

  it('maquinaCompatible: rechaza la máquina de otra planta', () => {
    expect(maquinaCompatible(13, MAQUINAS, 1)).toBe(false)
    expect(maquinaCompatible(11, MAQUINAS, 2)).toBe(false)
  })

  it('maquinaCompatible: rechaza la máquina que no está en la lista', () => {
    expect(maquinaCompatible(77, MAQUINAS, 1)).toBe(false)
    expect(maquinaCompatible('', MAQUINAS, 1)).toBe(true)
  })

  it('maquinaCompatible: compara ids numéricos aunque lleguen como texto', () => {
    expect(maquinaCompatible('11', MAQUINAS, 1)).toBe(true)
    expect(maquinaCompatible('13', MAQUINAS, '1' as any)).toBe(false)
    expect(maquinasDeLaPlanta(MAQUINAS, '1' as any).map((m) => m.id)).toEqual([11, 12])
  })
})

// ============================================================
// (b) Integración: OperationFormPage · incubation_load
// ============================================================
const PLANTA_NORTE = { id: 1, name: 'Planta Norte', code: 'PN' }
const PLANTA_SUR = { id: 2, name: 'Planta Sur', code: 'PS' }

beforeEach(() => {
  vi.clearAllMocks()
  get.mockImplementation((url: string) => {
    if (url.startsWith('/masters/incubators')) return Promise.resolve({ data: MAQUINAS })
    if (url.startsWith('/masters/hatchers')) return Promise.resolve({ data: [] })
    if (url.startsWith('/masters/hatcheries')) return Promise.resolve({ data: [PLANTA_NORTE, PLANTA_SUR] })
    if (url.startsWith('/lots')) return Promise.resolve({ data: [] })
    if (url.startsWith('/sap/references')) return Promise.resolve({ data: { references: [] } })
    return Promise.resolve({ data: [] })
  })
  post.mockResolvedValue({ data: { id: 999 } })
})

const abrirCargaDeIncubacion = async () => {
  render(
    <MemoryRouter initialEntries={['/operations/new']}>
      <ToastProvider><OperationFormPage /></ToastProvider>
    </MemoryRouter>)
  fireEvent.click(await screen.findByRole('button', { name: /process\.stages\.hatchery/ }))
  fireEvent.click(await screen.findByRole('button', { name: /eventsShort\.incubation_load/ }))
}

const selectorDePlanta = () => screen.findByRole('button', { name: /operations\.selectHatchery/ })
const selectorDeMaquina = () => screen.findByRole('button', { name: /operations\.selectIncubator/ })
const opcion = (nombre: RegExp) => screen.findByRole('button', { name: nombre })

describe('HAT-S2-05 · carga de incubación · máquinas por planta', () => {
  it('lista solo las máquinas de la planta elegida y limpia la máquina al cambiar de planta', async () => {
    await abrirCargaDeIncubacion()

    // 1) Elige la planta 1 (Norte)
    fireEvent.click(await selectorDePlanta())
    fireEvent.click(await opcion(/Planta Norte/))

    // 2) El desplegable de «Incubadora» ofrece SOLO las dos máquinas de la planta 1
    fireEvent.click(await selectorDeMaquina())
    const uno = await opcion(/Incubadora Uno/)
    expect(screen.getByRole('button', { name: /Incubadora Dos/ })).toBeTruthy()
    expect(screen.queryByRole('button', { name: /Incubadora Tres/ })).toBeNull()

    // 3) Elige una máquina de la planta 1
    fireEvent.click(uno)
    await waitFor(() => expect(screen.getByRole('button', { name: /Incubadora Uno/ })).toBeTruthy())

    // 4) Cambia a la planta 2 (Sur): la máquina elegida queda sin valor
    fireEvent.click(screen.getByRole('button', { name: /Planta Norte/ }))
    fireEvent.click(await opcion(/Planta Sur/))
    await waitFor(() => expect(screen.queryByRole('button', { name: /Incubadora Uno/ })).toBeNull())
    expect(await selectorDeMaquina()).toBeTruthy()

    // 5) Y el desplegable ya solo ofrece la máquina de la planta 2
    fireEvent.click(await selectorDeMaquina())
    expect(await opcion(/Incubadora Tres/)).toBeTruthy()
    expect(screen.queryByRole('button', { name: /Incubadora Uno/ })).toBeNull()
    expect(screen.queryByRole('button', { name: /Incubadora Dos/ })).toBeNull()
  })

  it('sin planta elegida lista todas las máquinas y las distingue por planta', async () => {
    await abrirCargaDeIncubacion()
    fireEvent.click(await selectorDeMaquina())
    expect(await opcion(/Incubadora Uno/)).toBeTruthy()
    expect(screen.getByRole('button', { name: /Incubadora Dos/ })).toBeTruthy()
    expect(screen.getByRole('button', { name: /Incubadora Tres/ })).toBeTruthy()
  })
})
