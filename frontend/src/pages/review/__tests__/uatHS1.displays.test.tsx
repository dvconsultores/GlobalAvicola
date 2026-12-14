/**
 * UAT `GA-UAT-HATCHERY-S1` · `SPEC 021` A4..A6 — revisión de un evento de incubadora.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Routes, Route } from 'react-router-dom'

const get = vi.fn()
vi.mock('../../../services/api', () => ({
  default: { get: (...a: any[]) => get(...a), post: vi.fn(), put: vi.fn(), delete: vi.fn() },
}))
const t = (k: string, o?: any) => (typeof o === 'string' ? o : k)
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t, i18n: { language: 'es', resolvedLanguage: 'es' } }),
}))

import ReviewDetail from '../ReviewDetail'
import { ToastProvider } from '../../../components/Toast'
import { useAuthStore } from '../../../stores/auth.store'

const montar = (extra: Record<string, any>) => {
  get.mockImplementation((url: string) => {
    if (String(url) === '/operations/55') {
      return Promise.resolve({
        data: {
          id: 55, event_type: 'incubation_load', event_date: '2026-12-01', status: 'in_review',
          lot_id: 9, lot_code: 'INC-1', lot_bird_type: 'hatchery', farm_name: 'Planta Norte',
          house_name: 'Setter 1', version: 1, observations: null,
          bird_movements: [], feed_movements: [], egg_movements: [], hatchery_params: [],
          sap_document_ref: null, ...extra,
        },
      })
    }
    return Promise.resolve({ data: [] })
  })
  return render(
    <MemoryRouter initialEntries={['/review/55']}>
      <Routes>
        <Route path="/review/:id" element={<ToastProvider><ReviewDetail /></ToastProvider>} />
      </Routes>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  get.mockReset()
  useAuthStore.setState({
    isAuthenticated: true, isLoading: false, token: null,
    user: {
      id: 5, username: 'hs1', first_name: 'H', last_name: 'S', email: 'h@x.com', role_id: 35,
      view_type: 'web', is_super_admin: false, company_id: 1, effective_company_id: 1,
      permissions: ['review:read'], company_business_units: [], granted_business_units: [],
      effective_business_units: [],
    } as any,
  })
})

describe('GA-UAT-HATCHERY-S1 · revisión de incubadora', () => {
  it('A4/A5 · planta, máquina y cantidad cargada; sin encabezado de alimento', async () => {
    montar({ hatchery_params: [{ quantity_loaded: 100 }] })
    await waitFor(() => expect(screen.getByText('Planta Norte')).toBeTruthy())
    expect(screen.getByText('Granja / Incubadora')).toBeTruthy()
    expect(screen.getByText('Galpón / Máquina')).toBeTruthy()
    expect(screen.getByText('Cargados: 100')).toBeTruthy()
    expect(screen.queryByText('review.feedMovements')).toBeNull()
  })

  it('A5 · la transferencia muestra lo transferido', async () => {
    montar({ event_type: 'transfer_to_hatcher', hatchery_params: [{ quantity_transferred: 80 }] })
    await waitFor(() => expect(screen.getByText('Transferidos: 80')).toBeTruthy())
  })

  it('A6 · las clases de huevo se leen en español', async () => {
    montar({
      event_type: 'egg_reception_classification',
      egg_movements: [{ egg_type: 'dirty', quantity: 60 }, { egg_type: 'dead_late', quantity: 2 }],
    })
    await waitFor(() => expect(screen.getByText(/Sucios/)).toBeTruthy())
    expect(screen.getByText(/Muertos tardíos/)).toBeTruthy()
    expect(screen.queryByText(/\(dirty\)/)).toBeNull()
  })
})
