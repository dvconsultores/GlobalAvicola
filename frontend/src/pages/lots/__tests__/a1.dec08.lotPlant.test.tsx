/**
 * `A1` · `DEC-08` / `DEC-13` (ratificadas el 23-12-2026) — la planta incubadora es la
 * ubicación operativa del lote de incubadora (opcional; sin granjas ficticias).
 *
 * Contrato que se prueba aquí (frontend):
 *
 *   · el alta de lote ofrece «Planta incubadora» SOLO para el tipo incubadora;
 *   · con planta elegida el payload lleva `hatchery_id`; sin elección viaja `null` explícito;
 *   · en cualquier otro tipo la clave `hatchery_id` ni siquiera viaja (el servidor la
 *     rechazaría con `RR-39`);
 *   · la granja deja de marcarse obligatoria en el lote de incubadora (sigue obligatoria
 *     —marcada— en los demás tipos);
 *   · el detalle muestra la planta del lote y advierte cuando el lote tiene eventos en otra
 *     planta (`hatchery_review_required`);
 *   · el control «Asignar planta» aparece solo con `lots:update` y lote de incubadora sin
 *     planta, y asigna con `PUT /lots/{id}`.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent, within } from '@testing-library/react'
import { MemoryRouter, Routes, Route } from 'react-router-dom'

const get = vi.fn()
const post = vi.fn()
const put = vi.fn()
/** `TraceabilityTree` exige las cuatro listas del contrato: sin ellas, el árbol revienta. */
const TRAZABILIDAD = {
  data: {
    egg_batches_sent: [], egg_batches_received: [],
    chick_batches_sent: [], chick_batches_received: [],
  },
}
vi.mock('../../../services/api', () => ({
  default: {
    get: (...a: any[]) => get(...a),
    post: (...a: any[]) => post(...a),
    put: (...a: any[]) => put(...a),
    patch: vi.fn(), delete: vi.fn(),
  },
}))
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string, f?: any) => (typeof f === 'string' ? f : k), i18n: { language: 'es' } }),
}))
const toastSuccess = vi.fn()
const toastError = vi.fn()
vi.mock('../../../components/Toast', async (importOriginal) => {
  const real = await importOriginal<any>()
  return {
    ...real,
    useToast: () => ({ success: toastSuccess, error: toastError, warning: vi.fn(), info: vi.fn() }),
  }
})

import LotFormPage from '../LotFormPage'
import LotDetailPage from '../LotDetailPage'
import { useAuthStore } from '../../../stores/auth.store'

const PLANTAS = [
  { id: 3, name: 'Planta Central', code: 'PC', is_active: true },
  { id: 5, name: 'Planta Baja', code: 'PB', is_active: true },
  { id: 6, name: 'Planta Baja Lógica', code: 'PBL', is_active: false },
]

function setSession(permissions: string[]) {
  useAuthStore.setState({
    isAuthenticated: true, isLoading: false, token: null,
    user: {
      id: 61, username: 'a1-dec08', first_name: 'A', last_name: '1', email: 'a1@x.com',
      role_id: 35, view_type: 'web', is_super_admin: false, company_id: 1, effective_company_id: 1,
      permissions,
      company_business_units: ['hatchery'], granted_business_units: ['hatchery'],
      effective_business_units: ['hatchery'],
    } as any,
  })
}

beforeEach(() => {
  get.mockReset(); post.mockReset(); put.mockReset()
  toastSuccess.mockReset(); toastError.mockReset()
  useAuthStore.setState({ user: null, isAuthenticated: false, isLoading: false, token: null })
  get.mockImplementation((url: string) => {
    const u = String(url)
    if (u.startsWith('/masters/farms')) return Promise.resolve({ data: [{ id: 1, name: 'Granja Uno' }] })
    if (u.startsWith('/masters/houses')) return Promise.resolve({ data: [{ id: 2, name: 'Galpón 2', farm_id: 1 }] })
    if (u.startsWith('/masters/hatcheries')) return Promise.resolve({ data: PLANTAS })
    if (u.includes('/traceability')) return Promise.resolve(TRAZABILIDAD)
    if (u.startsWith('/masters/')) return Promise.resolve({ data: [] })
    return Promise.resolve({ data: [] })
  })
  post.mockResolvedValue({ data: { id: 123 } })
})

// ══════════════════════════════════════════════════════════════════════════════
//  Alta de lote — selector «Planta incubadora» y payload
// ══════════════════════════════════════════════════════════════════════════════

const montarAlta = () => render(
  <MemoryRouter initialEntries={['/lots/new']}>
    <Routes>
      <Route path="/lots/new" element={<LotFormPage />} />
      <Route path="*" element={<div>navegado</div>} />
    </Routes>
  </MemoryRouter>,
)

/** Rellena código y tipo; espera a que carguen los maestros (la granja se habilita al final). */
const prepararAlta = async (tipo: string) => {
  fireEvent.change(screen.getByLabelText(/Código/), { target: { value: 'A1-DEC08' } })
  const combos = screen.getAllByRole('combobox')
  fireEvent.change(combos[0], { target: { value: tipo } })
  await waitFor(() => expect((screen.getAllByRole('combobox')[0] as HTMLSelectElement).disabled).toBe(false))
}

const enviar = async () => {
  fireEvent.click(screen.getByRole('button', { name: 'Crear Lote' }))
  await waitFor(() => expect(post).toHaveBeenCalled())
  const [url, payload] = post.mock.calls[0]
  expect(url).toBe('/lots')
  return payload
}

const etiquetaDe = (texto: RegExp) =>
  Array.from(document.querySelectorAll('label')).find((l) => texto.test((l.textContent || '').trim()))

describe('DEC-08 · alta de lote con planta incubadora', () => {
  it('DEC08-F01 · el selector «Planta incubadora» aparece solo con tipo incubadora', async () => {
    setSession(['lots:create', 'masters:read'])
    montarAlta()
    await prepararAlta('broiler')
    expect(screen.queryByLabelText('Planta incubadora'), 'broiler no lleva planta').toBeNull()

    fireEvent.change(screen.getAllByRole('combobox')[0], { target: { value: 'hatchery' } })
    const selector = await screen.findByLabelText('Planta incubadora')
    await waitFor(() => expect((selector as HTMLSelectElement).disabled).toBe(false))
    // Solo plantas activas: la dada de baja no es ubicación operativa válida.
    expect(within(selector).getByText('Planta Central')).toBeTruthy()
    expect(within(selector).queryByText('Planta Baja Lógica')).toBeNull()

    fireEvent.change(screen.getAllByRole('combobox')[0], { target: { value: 'grandparent' } })
    expect(screen.queryByLabelText('Planta incubadora'), 'grandparent no lleva planta').toBeNull()
  })

  it('DEC08-F02 · planta elegida ⇒ el payload lleva hatchery_id', async () => {
    setSession(['lots:create', 'masters:read'])
    montarAlta()
    await prepararAlta('hatchery')
    const selector = await screen.findByLabelText('Planta incubadora')
    await waitFor(() => expect((selector as HTMLSelectElement).disabled).toBe(false))
    fireEvent.change(selector, { target: { value: '5' } })

    const payload = await enviar()
    expect(payload.hatchery_id).toBe(5)
    expect(payload.bird_type).toBe('hatchery')
  })

  it('DEC08-F03 · lote de incubadora sin planta elegida ⇒ hatchery_id: null explícito', async () => {
    setSession(['lots:create', 'masters:read'])
    montarAlta()
    await prepararAlta('hatchery')
    await screen.findByLabelText('Planta incubadora')

    const payload = await enviar()
    expect(payload).toHaveProperty('hatchery_id', null)
  })

  it('DEC08-F04 · tipos que no son incubadora no envían la clave hatchery_id', async () => {
    for (const tipo of ['broiler', 'grandparent', 'breeder']) {
      setSession(['lots:create', 'masters:read'])
      post.mockClear()
      const { unmount } = montarAlta()
      await prepararAlta(tipo)
      const payload = await enviar()
      expect(payload.bird_type, tipo).toBe(tipo)
      expect('hatchery_id' in payload, `clave ausente en ${tipo}`).toBe(false)
      unmount()
    }
  })

  it('DEC08-F05 · el asterisco de Granja desaparece en incubadora y sigue en otro tipo', async () => {
    setSession(['lots:create', 'masters:read'])
    const { unmount } = montarAlta()
    await prepararAlta('broiler')
    const granjaBroiler = etiquetaDe(/^Granja/)
    expect(granjaBroiler, 'etiqueta Granja').toBeTruthy()
    expect(granjaBroiler!.querySelector('span[aria-hidden="true"]')?.textContent).toBe('*')
    unmount()

    montarAlta()
    await prepararAlta('hatchery')
    const granjaIncubadora = etiquetaDe(/^Granja/)
    expect(granjaIncubadora, 'etiqueta Granja en incubadora').toBeTruthy()
    expect(granjaIncubadora!.querySelector('span[aria-hidden="true"]')).toBeNull()
  })
})

// ══════════════════════════════════════════════════════════════════════════════
//  Detalle del lote — nombre de la planta, advertencia y asignación
// ══════════════════════════════════════════════════════════════════════════════

const montarDetalle = () => render(
  <MemoryRouter initialEntries={['/lots/77']}>
    <Routes><Route path="/lots/:id" element={<LotDetailPage />} /></Routes>
  </MemoryRouter>,
)

const loteBase = (extra: Record<string, any> = {}) => ({
  id: 77, lot_code: 'L-HAT-DEC08', bird_type: 'hatchery', status: 'active',
  farm_id: 1, farm_name: 'Granja Uno', house_id: 2, house_name: 'Galpón 2',
  ...extra,
})

const conDetalle = (lote: Record<string, any>) => {
  get.mockImplementation((url: string) => {
    const u = String(url)
    if (u === '/lots/77') return Promise.resolve({ data: { ...lote } })
    if (u.startsWith('/masters/hatcheries')) return Promise.resolve({ data: PLANTAS })
    if (u === '/lots/77/phases') return Promise.resolve({ data: [] })
    if (u.includes('/traceability')) return Promise.resolve(TRAZABILIDAD)
    return Promise.resolve({ data: [] })
  })
}

describe('DEC-08 · detalle del lote', () => {
  it('DEC08-F06 · el detalle muestra la planta del lote (nombre, no id crudo)', async () => {
    setSession(['lots:read'])
    conDetalle(loteBase({ hatchery_id: 3 }))
    montarDetalle()
    expect(await screen.findByText('Planta Central')).toBeTruthy()
    expect(screen.queryByText(/^3$/)).toBeNull()
  })

  it('DEC08-F07 · hatchery_review_required=true advierte; con false no', async () => {
    setSession(['lots:read'])
    conDetalle(loteBase({ hatchery_id: 3, hatchery_review_required: true }))
    const { unmount } = montarDetalle()
    expect(await screen.findByText(/Revisar la planta/)).toBeTruthy()
    unmount()

    conDetalle(loteBase({ hatchery_id: 3, hatchery_review_required: false }))
    montarDetalle()
    await screen.findByText('Planta Central')
    expect(screen.queryByText(/Revisar la planta/)).toBeNull()
  })

  it('DEC08-F08 · «Asignar planta» con lots:update y lote de incubadora sin planta ⇒ PUT /lots/{id}', async () => {
    setSession(['lots:read', 'lots:update'])
    conDetalle(loteBase({ hatchery_id: null }))
    put.mockResolvedValue({ data: { ...loteBase({ hatchery_id: 5 }) } })
    montarDetalle()

    const selector = await screen.findByLabelText('Planta incubadora')
    fireEvent.change(selector, { target: { value: '5' } })
    fireEvent.click(screen.getByRole('button', { name: 'Asignar planta' }))

    await waitFor(() => expect(put).toHaveBeenCalledWith('/lots/77', { hatchery_id: 5 }))
    await waitFor(() => expect(toastSuccess).toHaveBeenCalled())
  })

  it('DEC08-F09 · «Asignar planta» no se muestra sin lots:update ni con la planta ya asignada', async () => {
    // Sin permiso de edición de lotes.
    setSession(['lots:read'])
    conDetalle(loteBase({ hatchery_id: null }))
    const { unmount } = montarDetalle()
    await screen.findByText('Galpón 2')
    expect(screen.queryByRole('button', { name: 'Asignar planta' })).toBeNull()
    unmount()

    // Con permiso, pero la planta ya está asignada.
    setSession(['lots:read', 'lots:update'])
    conDetalle(loteBase({ hatchery_id: 3 }))
    montarDetalle()
    await screen.findByText('Planta Central')
    expect(screen.queryByRole('button', { name: 'Asignar planta' })).toBeNull()
  })

  it('DEC08-F09b · un lote que no es de incubadora no ofrece «Asignar planta»', async () => {
    setSession(['lots:read', 'lots:update'])
    conDetalle({ id: 77, lot_code: 'L-BR-1', bird_type: 'broiler', status: 'active', farm_id: 1, house_id: 2 })
    montarDetalle()
    await screen.findByText('L-BR-1')
    expect(screen.queryByRole('button', { name: 'Asignar planta' })).toBeNull()
  })
})
