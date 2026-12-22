/**
 * `RP-S1-05B` · UAT Reproductoras–Producción (bloque C) — el peso promedio (`avg_weight`) no
 * admite valores negativos ni no finitos. El servidor ya lo rechaza (finito y `>= 0` en el
 * alta); el asistente debe impedirlo ANTES de enviar y decir por qué.
 *
 * La matriz vive en la regla pura `validarObligatoriosDeOperacion` (mismo patrón que
 * `uatS1.requiredRules.test.ts`): vacío (`NaN` de `valueAsNumber`) o ausente = peso desconocido
 * (válido), `0` = válido, negativo o no finito = error. El último caso (AC-BP-05B-08) fija que
 * el control de la interfaz («Peso prom. (g)» de Machos/Hembras) declare `min="0"`.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { validarObligatoriosDeOperacion } from '../operationPayload'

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

/** Clave i18n del rechazo; su traducción es «El peso promedio no puede ser negativo.». */
const NEGATIVO = 'operations.weightNonNegative'
/** Clave i18n del valor no finito; su traducción es «El peso promedio debe ser un número.». */
const NO_NUMERO = 'operations.weightNotANumber'

const LOTE_CRIA = { id: 7, lot_code: 'L-BP-0001', bird_type: 'breeder', farm_id: 1, house_id: 55, status: 'active' }
const LOTE_ENGORDE = { id: 9, lot_code: 'L-BP-0002', bird_type: 'broiler', farm_id: 1, house_id: 55, status: 'active' }
const FARM = { id: 1, name: 'Granja Norte', code: 'GN' }
const GALPON_55 = { id: 55, name: 'Galpón 55', farm_id: 1, capacity: 5000 }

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
    if (url.startsWith('/lots')) return Promise.resolve({ data: [LOTE_CRIA, LOTE_ENGORDE] })
    if (url.startsWith('/masters/farms')) return Promise.resolve({ data: [FARM] })
    if (url.startsWith('/masters/houses')) return Promise.resolve({ data: [GALPON_55] })
    if (url.startsWith('/sap/references')) return Promise.resolve({ data: { references: [] } })
    return Promise.resolve({ data: [] })
  })
  post.mockResolvedValue({ data: { id: 999 } })
})

const montar = () => render(
  <MemoryRouter initialEntries={['/operations/new']}>
    <ToastProvider><OperationFormPage /></ToastProvider>
  </MemoryRouter>)

const abrirEvento = async (etapa: RegExp, evento: RegExp) => {
  fireEvent.click(await screen.findByRole('button', { name: etapa }))
  fireEvent.click(await screen.findByRole('button', { name: evento }))
}

describe('RP-S1-05B · peso promedio no negativo (regla pura)', () => {
  it('AC-BP-05B-01 · salida de aves con peso -999 en la fila de machos ⇒ error de peso', () => {
    expect(validarObligatoriosDeOperacion({
      event_type: 'bird_exit',
      bird_movements: [
        { sex: 'male', quantity: 100, avg_weight: -999 },
        { sex: 'female', quantity: 100 },
      ],
    })).toBe(NEGATIVO)
  })

  it('AC-BP-05B-02 · salida de aves con peso -0.01 en la fila de hembras ⇒ error de peso', () => {
    expect(validarObligatoriosDeOperacion({
      event_type: 'bird_exit',
      bird_movements: [
        { sex: 'male', quantity: 100 },
        { sex: 'female', quantity: 100, avg_weight: -0.01 },
      ],
    })).toBe(NEGATIVO)
  })

  it('AC-BP-05B-03 · peso 0 declarado ⇒ válido (el cero es un peso conocido)', () => {
    expect(validarObligatoriosDeOperacion({
      event_type: 'bird_exit',
      bird_movements: [{ sex: 'male', quantity: 100, avg_weight: 0 }],
    })).toBeNull()
  })

  it('AC-BP-05B-04 · peso positivo 2500.5 ⇒ válido', () => {
    expect(validarObligatoriosDeOperacion({
      event_type: 'bird_exit',
      bird_movements: [{ sex: 'male', quantity: 100, avg_weight: 2500.5 }],
    })).toBeNull()
  })

  it('AC-BP-05B-05 · peso vacío (`NaN` de `valueAsNumber`) o ausente ⇒ válido (peso desconocido)', () => {
    expect(validarObligatoriosDeOperacion({
      event_type: 'bird_exit',
      bird_movements: [{ sex: 'male', quantity: 100, avg_weight: Number.NaN }],
    })).toBeNull()
    expect(validarObligatoriosDeOperacion({
      event_type: 'bird_exit',
      bird_movements: [{ sex: 'male', quantity: 100, avg_weight: undefined }],
    })).toBeNull()
  })

  it('AC-BP-05B-06 · recolección de huevos con peso promedio -1 ⇒ error de peso', () => {
    expect(validarObligatoriosDeOperacion({
      event_type: 'egg_collection',
      egg_movements: [{ egg_type: 'fertile', quantity: 10, avg_weight: -1 }],
    })).toBe(NEGATIVO)
  })

  it('AC-BP-05B-07 · peso no finito (`Infinity`) ⇒ error de número', () => {
    expect(validarObligatoriosDeOperacion({
      event_type: 'bird_exit',
      bird_movements: [{ sex: 'male', quantity: 100, avg_weight: Number.POSITIVE_INFINITY }],
    })).toBe(NO_NUMERO)
  })

  it('las reglas existentes conservan su mensaje y su prioridad', () => {
    // Sin cantidad total la salida ya falla por cantidad: el mensaje conocido no cambia.
    expect(validarObligatoriosDeOperacion({
      event_type: 'bird_exit',
      bird_movements: [{ sex: 'male', avg_weight: -999 }, { sex: 'female' }],
    })).toBe('operations.quantityRequired')
    // El pesaje sigue exigiendo un peso mayor a cero (`RR-20`).
    expect(validarObligatoriosDeOperacion({
      event_type: 'weight_recording',
      bird_movements: [{ quantity: 50 }],
    })).toBe('operations.weightRequired')
  })
})

describe('RP-S1-05B · el control de peso promedio no admite negativos', () => {
  it('AC-BP-05B-08 · «Peso prom. (g)» de Machos en la salida de aves declara min="0"', async () => {
    montar()
    await abrirEvento(/Engorde/, /bird_exit/)
    const macho = document.querySelector('input[name="bird_movements.0.avg_weight"]')
    expect(macho, 'campo bird_movements.0.avg_weight de Machos').toBeTruthy()
    expect(macho!.getAttribute('min')).toBe('0')
    const hembra = document.querySelector('input[name="bird_movements.1.avg_weight"]')
    expect(hembra, 'campo bird_movements.1.avg_weight de Hembras').toBeTruthy()
    expect(hembra!.getAttribute('min')).toBe('0')
  })
})
