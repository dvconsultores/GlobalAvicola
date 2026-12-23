/**
 * SEC-04-01 · RED jsdom — seguimiento de frontend de la contención de catálogos globales.
 *
 * El backend ya reserva el alta, la renombrada y la baja de `breeds` y `productive-phases`
 * a la autoridad global (`MasterService._CATALOGOS_SOLO_AUTORIDAD_GLOBAL`, `SEC-04-01` C-1)
 * y responde 403 a cualquier otro rol. La pantalla de maestros seguía ofreciendo esos
 * controles a un rol de empresa con `masters:create|update|delete`: el usuario los pulsaba
 * y el guardado devolvía 403. Debe verlos de SOLO LECTURA, con el aviso correspondiente.
 *
 * Controles: ninguna otra entidad cambia (`farms` conserva sus controles) y el SuperAdmin
 * (autoridad global) conserva el comportamiento actual sobre `breeds`.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'

const get = vi.fn()
const post = vi.fn()
const put = vi.fn()
const del = vi.fn()
vi.mock('../../../services/api', () => ({
  default: {
    get: (...a: any[]) => get(...a), post: (...a: any[]) => post(...a),
    put: (...a: any[]) => put(...a), delete: (...a: any[]) => del(...a),
  },
}))
vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (k: string, f?: string) => f ?? k }) }))

import MasterListPage from '../MasterListPage'
import { useAuthStore } from '../../../stores/auth.store'

/** Aviso de solo lectura para catálogos globales (texto del fallback de la clave i18n). */
const AVISO = 'Catálogo global de plataforma: solo lectura (lo administra la autoridad global)'

/** Una fila vigente y una dada de baja: cubre las dos ventanas de escritura de la fila. */
const ROWS = [
  { id: 1, name: 'Broiler', code: 'BR', order: 1, is_active: true },
  { id: 2, name: 'Layer', code: 'LY', order: 2, is_active: false },
]

function setSession(permissions: string[], isSuperAdmin = false) {
  useAuthStore.setState({
    isAuthenticated: true, isLoading: false, token: null,
    user: {
      id: 99, username: 'probe', first_name: 'P', last_name: 'Q', email: 'p@x.com',
      role_id: 3, view_type: 'web', is_super_admin: isSuperAdmin, company_id: 1, effective_company_id: 1,
      permissions,
      company_business_units: [], granted_business_units: [], effective_business_units: [],
    } as any,
  })
}

beforeEach(() => {
  get.mockReset()
  useAuthStore.setState({ user: null, isAuthenticated: false, isLoading: false, token: null })
  get.mockImplementation((url: string) => {
    if (String(url).startsWith('/masters/')) return Promise.resolve({ data: ROWS, headers: { 'x-total-count': '2' } })
    return Promise.resolve({ data: [] })
  })
})

const COLS = [{ key: 'name', labelKey: 'masters.fields.name' }]

const montar = (entity: string) => render(
  <MemoryRouter>
    <MasterListPage entity={entity} titleKey={`masters.${entity}`} columns={COLS} />
  </MemoryRouter>,
)

/** Las filas se pintan (el rojo, si llega, es funcional y no de montaje). */
const esperarFilas = async () => {
  await waitFor(() => expect(screen.getByText('Broiler')).toBeTruthy())
  expect(screen.getByText('Layer')).toBeTruthy()
}

const TODOS_LOS_PERMISOS_MAESTROS = [
  'masters:read', 'masters:create', 'masters:update', 'masters:delete',
]

describe('SEC-04-01 · catálogos globales de solo lectura para el rol de empresa', () => {
  it('breeds: rol de empresa con masters:* ve las filas, sin escritura y con aviso', async () => {
    setSession(TODOS_LOS_PERMISOS_MAESTROS)
    montar('breeds')
    await esperarFilas()

    expect(screen.queryByText('Nuevo')).toBeNull()
    expect(screen.queryByText('common.edit')).toBeNull()
    expect(screen.queryByText('Desactivar')).toBeNull()
    expect(screen.queryByText('Reactivar')).toBeNull()
    expect(screen.getByText(AVISO)).toBeTruthy()
  })

  it('productive-phases: rol de empresa con masters:* ve las filas, sin escritura y con aviso', async () => {
    setSession(TODOS_LOS_PERMISOS_MAESTROS)
    montar('productive-phases')
    await esperarFilas()

    expect(screen.queryByText('Nuevo')).toBeNull()
    expect(screen.queryByText('common.edit')).toBeNull()
    expect(screen.queryByText('Desactivar')).toBeNull()
    expect(screen.queryByText('Reactivar')).toBeNull()
    expect(screen.getByText(AVISO)).toBeTruthy()
  })

  it('control: farms con masters:* conserva Nuevo/Editar/Desactivar', async () => {
    setSession(TODOS_LOS_PERMISOS_MAESTROS)
    montar('farms')
    await esperarFilas()

    expect(screen.getAllByText('Nuevo').length).toBeGreaterThan(0)
    expect(screen.getAllByText('common.edit').length).toBeGreaterThan(0)
    expect(screen.getAllByText('Desactivar').length).toBeGreaterThan(0)
    expect(screen.queryByText(AVISO)).toBeNull()
  })

  it('control: SuperAdmin (autoridad global) conserva la escritura en breeds', async () => {
    setSession(TODOS_LOS_PERMISOS_MAESTROS, true)
    montar('breeds')
    await esperarFilas()

    expect(screen.getAllByText('Nuevo').length).toBeGreaterThan(0)
    expect(screen.getAllByText('common.edit').length).toBeGreaterThan(0)
    expect(screen.getAllByText('Desactivar').length).toBeGreaterThan(0)
    expect(screen.queryByText(AVISO)).toBeNull()
  })
})
