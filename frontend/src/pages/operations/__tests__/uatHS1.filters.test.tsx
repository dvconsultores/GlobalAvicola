/**
 * UAT `GA-UAT-HATCHERY-S1` · `SPEC 021` E1..E3 — filtros de etapa, retorno y entrada por menú.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent, cleanup } from '@testing-library/react'
import { MemoryRouter, Routes, Route } from 'react-router-dom'

const get = vi.fn()
const post = vi.fn()
vi.mock('../../../services/api', () => ({
  default: {
    get: (...a: any[]) => get(...a), post: (...a: any[]) => post(...a),
    put: vi.fn(), patch: vi.fn(), delete: vi.fn(),
  },
}))
const mocks = vi.hoisted(() => ({
  t: (k: string, f?: any) => (typeof f === 'string' ? f : k),
  toast: { success: () => {}, error: () => {}, warning: () => {}, info: () => {} },
}))
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: mocks.t, i18n: { language: 'es', resolvedLanguage: 'es' } }),
}))
vi.mock('../../../components/Toast', async (importOriginal) => ({
  ...(await importOriginal<any>()), useToast: () => mocks.toast,
}))

import OperationListPage from '../OperationListPage'
import MenuHubPage from '../MenuHubPage'
import ReviewCenter from '../../review/ReviewCenter'
import ApprovalPanel from '../../approvals/ApprovalPanel'
import LotListPage from '../../lots/LotListPage'
import { useAuthStore } from '../../../stores/auth.store'
import { useCompanyStore } from '../../../stores/company.store'

const EVENTO = {
  id: 1, lot_id: 1, lot_code: 'INC-1', event_type: 'mortality_recording', event_date: '2026-12-01',
  status: 'approved', version: 1,
}

const montar = (elemento: React.ReactElement, ruta = '/') =>
  render(<MemoryRouter initialEntries={[ruta]}>{elemento}</MemoryRouter>)

const ultimaPeticion = (prefijo: string) => {
  const llamadas = get.mock.calls.filter((c) => String(c[0]).startsWith(prefijo))
  const [url, opciones] = llamadas[llamadas.length - 1] ?? ['', undefined]
  return { ...Object.fromEntries(new URLSearchParams(String(url).split('?')[1] ?? '')), ...(opciones?.params ?? {}) }
}

beforeEach(() => {
  sessionStorage.clear()
  get.mockReset()
  post.mockReset()
  post.mockResolvedValue({ data: { access_token: 'a.b.c', refresh_token: 'r' } })
  get.mockImplementation((url: string) => {
    const u = String(url)
    if (u === '/operations') return Promise.resolve({ data: [EVENTO], headers: { 'x-total-count': '1' } })
    if (u.startsWith('/review/pending') || u.startsWith('/approvals/pending')) {
      return Promise.resolve({ data: { events: [], total: 0 } })
    }
    if (u.startsWith('/masters/farms')) return Promise.resolve({ data: [{ id: 3, name: 'Planta Norte' }] })
    return Promise.resolve({ data: [], headers: {} })
  })
  useAuthStore.setState({
    isAuthenticated: true, isLoading: false, token: null,
    user: {
      id: 8, username: 'hs1', first_name: 'H', last_name: 'S', email: 'h@x.com', role_id: 35,
      view_type: 'web', is_super_admin: true, company_id: 1, effective_company_id: 1,
      permissions: ['operations:read', 'review:read', 'approvals:read', 'lots:read'],
      company_business_units: ['hatchery'], granted_business_units: ['hatchery'], effective_business_units: ['hatchery'],
    } as any,
  })
})

const selectorDeGranja = async () => {
  await waitFor(() => expect(screen.getAllByText('Planta Norte').length).toBeGreaterThan(0))
  return screen.getAllByText('Planta Norte')[0].closest('select') as HTMLSelectElement
}

describe('E1 · la etapa se filtra en el servidor', () => {
  it('envía `stage` y pinta lo que el servidor devuelve', async () => {
    montar(<OperationListPage />)
    await selectorDeGranja()
    const etapas = screen.getAllByRole('combobox')[0]
    fireEvent.change(etapas, { target: { value: '__stage__hatchery' } })

    await waitFor(() => expect(ultimaPeticion('/operations').stage).toBe('hatchery'))
    expect(ultimaPeticion('/operations').event_type).toBeUndefined()
    // El filtro anterior (en cliente, por tipo) ocultaba este registro.
    await waitFor(() => expect(screen.getAllByText('INC-1').length).toBeGreaterThan(0))
  })
})

describe('E2 · los filtros sobreviven a salir y volver', () => {
  it('Centro de Revisión: lote y granja', async () => {
    montar(<ReviewCenter />)
    fireEvent.change(await selectorDeGranja(), { target: { value: '3' } })
    fireEvent.change(screen.getByTestId('review-filter-lot'), { target: { value: 'INC' } })
    await waitFor(() => expect(ultimaPeticion('/review/pending').lot_code).toBe('INC'))
    cleanup()
    get.mockClear()

    montar(<ReviewCenter />)
    await waitFor(() => expect(ultimaPeticion('/review/pending').lot_code).toBe('INC'))
    expect(ultimaPeticion('/review/pending').farm_id).toBe('3')
  })

  it('Centro de Revisión: la pestaña elegida', async () => {
    montar(<ReviewCenter />, '/review?status=returned')
    await waitFor(() => expect(ultimaPeticion('/review/pending').status).toBe('returned'))
    cleanup()
    get.mockClear()

    montar(<ReviewCenter />, '/review')
    await waitFor(() => expect(ultimaPeticion('/review/pending').status).toBe('returned'))
  })

  it('Aprobaciones: granja', async () => {
    montar(<ApprovalPanel />)
    fireEvent.change(await selectorDeGranja(), { target: { value: '3' } })
    await waitFor(() => expect(ultimaPeticion('/approvals/pending').farm_id).toBe('3'))
    cleanup()
    get.mockClear()

    montar(<ApprovalPanel />)
    await waitFor(() => expect(ultimaPeticion('/approvals/pending').farm_id).toBe('3'))
  })

  it('Lotes: granja', async () => {
    montar(<LotListPage />)
    fireEvent.change(await selectorDeGranja(), { target: { value: '3' } })
    await waitFor(() => expect(ultimaPeticion('/lots').farm_id).toBe('3'))
    cleanup()
    get.mockClear()

    montar(<LotListPage />)
    await waitFor(() => expect(ultimaPeticion('/lots').farm_id).toBe('3'))
  })
})

describe('E3 · entrada por menú, cierre de sesión y cambio de empresa', () => {
  const sembrar = () => {
    sessionStorage.setItem('ga.filters.review.farmId', '3')
    sessionStorage.setItem('ga.filters.operations.lotCode', 'INC')
    sessionStorage.setItem('access_token', 'intacto')
  }
  const filtros = () => Object.keys(sessionStorage).filter((k) => k.startsWith('ga.filters.'))

  it('abrir un menú empieza sin filtros y no toca la sesión', async () => {
    sembrar()
    montar(
      <Routes><Route path="/menu/:menuKey" element={<MenuHubPage />} /></Routes>,
      '/menu/poultry',
    )
    await waitFor(() => expect(filtros()).toEqual([]))
    expect(sessionStorage.getItem('access_token')).toBe('intacto')
  })

  it('cerrar sesión los borra', () => {
    sembrar()
    useAuthStore.getState().logout()
    expect(filtros()).toEqual([])
  })

  it('cambiar de empresa los borra', async () => {
    sembrar()
    useAuthStore.setState({ fetchMe: vi.fn(async () => {}) } as any)
    await useCompanyStore.getState().switchCompany(2, 'Otra')
    expect(filtros()).toEqual([])
  })
})
