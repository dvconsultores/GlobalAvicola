/**
 * `DEC-02` · fase 1 — corregir la CANTIDAD de huevos de una recolección.
 *
 * El backend expone `egg_movements[<id>].quantity` en `correctable-fields` con
 * `row_label` = TIPO de huevo (`fertile`, `dirty`, `broken`, `infertile`, `discarded`,
 * `commercial`). El formulario debe etiquetar la fila con el tipo de huevo (no con el sexo del
 * ave), la cantidad no admite valor vacío y los rechazos de negocio (`RR-43`/`BR-02`) llegan
 * como `detail` en español y se muestran con el manejo de errores existente.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Routes, Route } from 'react-router-dom'

const get = vi.fn()
const post = vi.fn()
vi.mock('../../../services/api', () => ({
  default: {
    get: (...a: any[]) => get(...a), post: (...a: any[]) => post(...a),
    put: vi.fn(), delete: vi.fn(),
  },
}))

// Idioma activo de la prueba: permite comprobar la etiqueta en inglés.
let idioma: 'es' | 'en' = 'es'

// Traducciones mínimas (es/en) de las claves que el formulario usa.
const DICC: Record<string, Record<string, string>> = {
  es: {
    'corrections.fields.egg_movements.quantity': 'Cantidad de huevos',
    'corrections.row': 'fila {{id}}',
    'corrections.eggType.fertile': 'Fértil',
    'corrections.eggType.dirty': 'Sucio',
    'corrections.eggType.broken': 'Roto',
    'corrections.eggType.infertile': 'Infértil',
    'corrections.eggType.discarded': 'Descartado',
    'corrections.eggType.commercial': 'Comercial',
    'corrections.sex.male': 'Macho',
    'corrections.noFields': 'Este evento no admite correcciones en su estado actual.',
    'corrections.correctedRequired': 'Indique el valor corregido.',
    'corrections.valueNumeric': 'El valor debe ser un número.',
    'corrections.reasonMin': 'El motivo debe tener al menos 5 caracteres.',
    'review.saveCorrection': 'Guardar Corrección',
    'review.reasonPlaceholder': 'Explica por qué se corrige este valor...',
  },
  en: {
    'corrections.fields.egg_movements.quantity': 'Egg quantity',
    'corrections.row': 'row {{id}}',
    'corrections.eggType.fertile': 'Fertile',
    'corrections.eggType.dirty': 'Dirty',
    'corrections.eggType.broken': 'Broken',
    'corrections.eggType.infertile': 'Infertile',
    'corrections.eggType.discarded': 'Discarded',
    'corrections.eggType.commercial': 'Commercial',
    'corrections.noFields': 'This event cannot be corrected in its current state.',
    'corrections.correctedRequired': 'Enter the corrected value.',
    'corrections.valueNumeric': 'The value must be a number.',
    'corrections.reasonMin': 'The reason must be at least 5 characters long.',
    'review.saveCorrection': 'Save Correction',
    'review.reasonPlaceholder': 'Explain why this value is corrected...',
  },
}
const t = (k: string, o?: any) => String(DICC[idioma][k] ?? k).replace(/\{\{(\w+)\}\}/g, (_m, p) => String(o?.[p] ?? ''))
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t,
    i18n: { get language() { return idioma }, get resolvedLanguage() { return idioma } },
  }),
}))

const toastError = vi.fn()
const toastSuccess = vi.fn()
vi.mock('../../../components/Toast', async (importOriginal) => {
  const actual = await importOriginal<any>()
  return { ...actual, useToast: () => ({ success: toastSuccess, error: toastError, warning: vi.fn(), info: vi.fn() }) }
})

import CorrectionForm from '../CorrectionForm'
import ReviewDetail from '../ReviewDetail'
import { describirCampoCorregido } from '../../../utils/correctionFields'
import { ToastProvider } from '../../../components/Toast'
import { useAuthStore } from '../../../stores/auth.store'

const EVENTO = {
  id: 55, event_type: 'egg_collection', event_date: '2026-09-10', status: 'in_review',
  lot_id: 7, farm_id: 1, house_id: 2, version: 1, observations: null,
  bird_movements: [], feed_movements: [], egg_movements: [], sap_document_ref: null,
}

// `correctable-fields` del backend para una recolección de huevos: una fila por tipo de huevo.
const CAMPOS_HUEVOS = [
  {
    field_name: 'egg_movements[7].quantity', label_key: 'corrections.fields.egg_movements.quantity',
    current_value: '100', row_id: 7, row_label: 'fertile', value_type: 'integer',
  },
  {
    field_name: 'egg_movements[8].quantity', label_key: 'corrections.fields.egg_movements.quantity',
    current_value: '40', row_id: 8, row_label: 'dirty', value_type: 'integer',
  },
]

function setSession(permissions: string[]) {
  useAuthStore.setState({
    isAuthenticated: true, isLoading: false, token: null,
    user: {
      id: 5, username: 'dec02c', first_name: 'U', last_name: 'S', email: 'u@x.com',
      role_id: 35, view_type: 'web', is_super_admin: false, company_id: 1,
      effective_company_id: 1, permissions,
      company_business_units: [], granted_business_units: [], effective_business_units: [],
    } as any,
  })
}

const montarForm = (campos: any[]) => {
  get.mockImplementation((url: string) => {
    const u = String(url)
    if (u === '/operations/55') return Promise.resolve({ data: { ...EVENTO } })
    if (u === '/corrections/events/55/correctable-fields') return Promise.resolve({ data: campos })
    if (u.startsWith('/masters/correction-types')) return Promise.resolve({ data: [{ id: 1, name: 'Error de digitación' }] })
    return Promise.resolve({ data: [] })
  })
  return render(
    <MemoryRouter initialEntries={['/review/55/correct']}>
      <Routes>
        <Route path="/review/:id/correct" element={<ToastProvider><CorrectionForm /></ToastProvider>} />
        <Route path="/review/:id" element={<div>detalle</div>} />
      </Routes>
    </MemoryRouter>,
  )
}

const selectorCampo = () => screen.getAllByRole('combobox')[0] as HTMLSelectElement
const etiquetasDelSelector = () => Array.from(selectorCampo().options).map((o) => o.textContent)

/** `SPEC 020 §6` · `RR-27`: el tipo de corrección es obligatorio para poder enviar. */
const elegirTipoDeCorreccion = () => {
  fireEvent.change(screen.getByTestId('correction-type'), { target: { value: '1' } })
}

beforeEach(() => {
  get.mockReset(); post.mockReset(); vi.clearAllMocks()
  post.mockResolvedValue({ data: {} })
  idioma = 'es'
  setSession(['review:read', 'corrections:correct'])
})

describe('DEC-02 fase 1 · cantidad de huevos corregible', () => {
  it('(a) `egg_movements[7].quantity` se describe con etiqueta traducida + fila, nunca crudo', () => {
    const texto = describirCampoCorregido(t, 'egg_movements[7].quantity')
    expect(texto).toBe('Cantidad de huevos · fila 7')
    expect(texto).not.toContain('egg_movements[')
    expect(texto).not.toContain('quantity')
  })

  it('(a) el historial de correcciones muestra la cantidad de huevos legible, no el nombre crudo', async () => {
    const HISTORIAL = [{
      id: 9, event_id: 55, field_name: 'egg_movements[7].quantity',
      original_value: '100', corrected_value: '80', original_display: null, corrected_display: null,
      reason: 'recuento mal digitado', created_at: '2026-09-10T09:00:00Z', corrected_by_name: 'María Ruiz',
    }]
    get.mockImplementation((url: string) => {
      const u = String(url)
      if (u === '/operations/55') return Promise.resolve({ data: { ...EVENTO } })
      if (u === '/corrections/event/55') return Promise.resolve({ data: HISTORIAL })
      return Promise.resolve({ data: [] })
    })
    render(
      <MemoryRouter initialEntries={['/review/55']}>
        <Routes>
          <Route path="/review/:id" element={<ToastProvider><ReviewDetail /></ToastProvider>} />
        </Routes>
      </MemoryRouter>,
    )
    await waitFor(() => expect(document.body.textContent).toContain('Cantidad de huevos'))
    const cuerpo = document.body.textContent || ''
    expect(cuerpo).toContain('Cantidad de huevos · fila 7')
    expect(cuerpo).not.toContain('egg_movements[')
    expect(cuerpo).toContain('"100" → "80"')
  })

  it('(b) el selector lista cada fila de huevos con su TIPO (fértil, sucio), no el sexo del ave', async () => {
    montarForm(CAMPOS_HUEVOS)
    await waitFor(() => expect(selectorCampo().options.length).toBe(2))

    const etiquetas = etiquetasDelSelector()
    // igual que en los submovimientos de aves: etiqueta traducida + fila + tipo de huevo
    expect(etiquetas[0]).toBe('Cantidad de huevos · fila 7 (Fértil)')
    expect(etiquetas[1]).toBe('Cantidad de huevos · fila 8 (Sucio)')
    expect(etiquetas.join(' | ')).not.toContain('egg_movements[')
    // la fila de huevos no se rotula con el sexo del ave
    expect(etiquetas.join(' | ')).not.toContain('Macho')
  })

  it('(c) corregir la cantidad envía el `field_name` del submovimiento y el valor corregido', async () => {
    montarForm(CAMPOS_HUEVOS)
    await waitFor(() => expect(selectorCampo().options.length).toBe(2))

    // el campo por defecto es la primera fila de huevos y su control es numérico entero
    expect(selectorCampo().value).toBe('egg_movements[7].quantity')
    const original = screen.getByTestId('correction-original') as HTMLInputElement
    expect(original.value).toBe('100')
    expect(original.readOnly).toBe(true)
    const corregido = screen.getByTestId('correction-corrected') as HTMLInputElement
    expect(corregido.getAttribute('type')).toBe('number')
    expect(corregido.getAttribute('step')).toBe('1')

    fireEvent.change(corregido, { target: { value: '80' } })
    elegirTipoDeCorreccion()
    fireEvent.change(screen.getByPlaceholderText(/Explica por qué/), { target: { value: 'recuento mal digitado' } })
    fireEvent.click(screen.getByRole('button', { name: /Guardar Corrección/ }))

    await waitFor(() => expect(post).toHaveBeenCalledTimes(1))
    expect(post).toHaveBeenCalledWith('/corrections', expect.objectContaining({
      event_id: 55,
      field_name: 'egg_movements[7].quantity',
      original_value: '100',
      corrected_value: '80',
      correction_type_id: 1,
      reason: 'recuento mal digitado',
    }))
    expect(toastError).not.toHaveBeenCalled()
  })

  it('(d) la cantidad de huevos vacía NO se envía: error inline y sin POST', async () => {
    montarForm(CAMPOS_HUEVOS)
    await waitFor(() => expect(selectorCampo().options.length).toBe(2))

    // tipo y motivo completos, pero la cantidad se deja vacía
    elegirTipoDeCorreccion()
    fireEvent.change(screen.getByPlaceholderText(/Explica por qué/), { target: { value: 'recuento mal digitado' } })
    const corregido = screen.getByTestId('correction-corrected') as HTMLInputElement
    fireEvent.change(corregido, { target: { value: '   ' } })
    fireEvent.click(screen.getByRole('button', { name: /Guardar Corrección/ }))

    await waitFor(() => expect(screen.getByTestId('correction-error')).toBeTruthy())
    expect(screen.getByTestId('correction-error').textContent).toBe('Indique el valor corregido.')
    expect(screen.queryAllByTestId('correction-error').length).toBe(1)
    expect(post).not.toHaveBeenCalled()
  })

  it('(e) un rechazo de negocio BR-02 del backend se muestra al usuario con su mensaje', async () => {
    const DETALLE = 'La cantidad corregida (50) deja el saldo de huevos del lote en negativo.'
    post.mockRejectedValue({ response: { status: 422, data: { detail: DETALLE } } })
    montarForm(CAMPOS_HUEVOS)
    await waitFor(() => expect(selectorCampo().options.length).toBe(2))

    fireEvent.change(screen.getByTestId('correction-corrected'), { target: { value: '50' } })
    elegirTipoDeCorreccion()
    fireEvent.change(screen.getByPlaceholderText(/Explica por qué/), { target: { value: 'recuento mal digitado' } })
    fireEvent.click(screen.getByRole('button', { name: /Guardar Corrección/ }))

    await waitFor(() => expect(toastError).toHaveBeenCalledWith(expect.stringContaining(DETALLE)))
    expect(typeof toastError.mock.calls[0][0]).toBe('string')
    // no se navega fuera del formulario: el operador puede corregir el valor
    expect(toastSuccess).not.toHaveBeenCalled()
  })

  it('(f) en inglés la fila de huevos se rotula con el tipo (`Egg quantity (Fertile)`)', async () => {
    idioma = 'en'
    montarForm(CAMPOS_HUEVOS)
    await waitFor(() => expect(selectorCampo().options.length).toBe(2))

    const etiquetas = etiquetasDelSelector()
    expect(etiquetas[0]).toBe('Egg quantity · row 7 (Fertile)')
    expect(etiquetas[1]).toBe('Egg quantity · row 8 (Dirty)')
    expect(describirCampoCorregido(t, 'egg_movements[7].quantity')).toBe('Egg quantity · row 7')
  })
})
