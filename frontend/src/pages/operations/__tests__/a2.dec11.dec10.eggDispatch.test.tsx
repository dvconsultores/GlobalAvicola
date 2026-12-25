/**
 * `DEC-11` / `DEC-10` (ratificadas el 23-12-2026) · `RR-40` / `RR-41` — el destino del despacho
 * de huevos.
 *
 * Decisiones ratificadas: el despacho de huevos declara su DESTINO —planta incubadora
 * (`destination_hatchery_id`) o granja (`destination_farm_id`)— y, cuando el destino es una
 * planta incubadora, el transporte es obligatorio. El formato anterior (`hatchery_params[0]
 * .incubator_id`, que listaba máquinas de la planta) ya no se envía: el destino es la planta.
 *
 * Aquí se prueba:
 *
 *   · `errorDeDestinoDeDespacho` (función pura) devuelve la clave i18n o `null`;
 *   · el asistente ofrece «Tipo de destino» (planta por omisión / granja), el selector de plantas
 *     del catálogo, y marca «Transporte» obligatorio sólo cuando el destino es una planta;
 *   · la compuerta corre antes del POST, con los mensajes ratificados;
 *   · el detalle muestra «Planta incubadora destino» con el nombre cuando la lectura lo trae.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Routes, Route } from 'react-router-dom'

const get = vi.fn()
const post = vi.fn()
vi.mock('../../../services/api', () => ({
  default: {
    get: (...a: any[]) => get(...a),
    post: (...a: any[]) => post(...a),
    put: vi.fn(), patch: vi.fn(), delete: vi.fn(),
  },
}))

/**
 * El diccionario en español se lee del repositorio para que los dos mensajes ratificados se
 * afirmen como TEXTO visible (no como clave): el resto de claves conserva el comportamiento de
 * las pruebas del módulo (`t(clave, textoPorOmision)` ⇒ texto por omisión, si no la clave).
 */
vi.mock('react-i18next', async () => {
  const fs = await import('node:fs')
  const path = await import('node:path')
  // El diccionario se busca desde el directorio de ejecución (`frontend`) o desde la raíz del
  // repositorio, según desde dónde se invoque vitest.
  const ruta = [
    path.resolve(process.cwd(), 'public/locales/es/translation.json'),
    path.resolve(process.cwd(), 'frontend/public/locales/es/translation.json'),
  ].find((r) => fs.existsSync(r))!
  const es = JSON.parse(fs.readFileSync(ruta, 'utf8'))
  const buscar = (clave: string): unknown =>
    clave.split('.').reduce<any>((o, parte) => (o && typeof o === 'object' ? o[parte] : undefined), es)
  const RATIFICADAS = new Set([
    'operations.dispatchDestinationRequired',
    'operations.dispatchTransportRequired',
  ])
  return {
    useTranslation: () => ({
      i18n: { language: 'es' },
      t: (k: string, f?: any) => {
        if (RATIFICADAS.has(k)) {
          const valor = buscar(k)
          return typeof valor === 'string' ? valor : k
        }
        return typeof f === 'string' ? f : k
      },
    }),
  }
})

import OperationFormPage from '../OperationFormPage'
import OperationDetailPage from '../OperationDetailPage'
import { ToastProvider } from '../../../components/Toast'
import { useAuthStore } from '../../../stores/auth.store'
import { errorDeDestinoDeDespacho } from '../operationPayload'

const LOTE_PRODUCCION = { id: 8, lot_code: 'L-GP-2099-02', farm_id: 1, house_id: 55, status: 'active' }
const GALPON_55 = { id: 55, name: 'Galpón 55', farm_id: 1, capacity: 5000 }
const PLANTA_NORTE = { id: 1, name: 'Planta Norte', code: 'PN', farm_id: 1 }
const PLANTA_SUR = { id: 2, name: 'Planta Sur', code: 'PS', farm_id: 1 }
const GRANJA_NORTE = { id: 1, name: 'Granja Norte', code: 'GN' }
const INCUBADORA_UNO = { id: 11, name: 'Incubadora Uno', code: 'INC-1', hatchery_id: 1 }
const NACEDORA_UNO = { id: 21, name: 'Nacedora Uno', code: 'NAC-1', hatchery_id: 1 }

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
    if (url.startsWith('/lots')) return Promise.resolve({ data: [LOTE_PRODUCCION] })
    if (url.startsWith('/masters/farms')) return Promise.resolve({ data: [GRANJA_NORTE] })
    if (url.startsWith('/masters/houses')) return Promise.resolve({ data: [GALPON_55] })
    if (url.startsWith('/masters/hatcheries')) return Promise.resolve({ data: [PLANTA_NORTE, PLANTA_SUR] })
    if (url.startsWith('/masters/incubators')) return Promise.resolve({ data: [INCUBADORA_UNO] })
    if (url.startsWith('/masters/hatchers')) return Promise.resolve({ data: [NACEDORA_UNO] })
    if (url.startsWith('/masters/transports')) return Promise.resolve({ data: [{ id: 1, name: 'Camión', plate: 'ABC-123' }] })
    if (url.startsWith('/sap/references')) return Promise.resolve({ data: { references: [] } })
    return Promise.resolve({ data: [] })
  })
  post.mockResolvedValue({ data: { id: 999 } })
  useAuthStore.setState({ user: null, isAuthenticated: false, isLoading: false, token: null })
})

// ══════════════════════════════════════════════════════════════════════════════
//  `DEC-11` / `DEC-10` · `RR-40` / `RR-41` — función pura (espejo del servidor)
// ══════════════════════════════════════════════════════════════════════════════

describe('DEC-11 / DEC-10 · errorDeDestinoDeDespacho (puro)', () => {
  it('DEC10-01 · despacho sin planta, sin granja y sin incubadora ⇒ clave del destino', () => {
    expect(errorDeDestinoDeDespacho('egg_dispatch', {}))
      .toBe('operations.dispatchDestinationRequired')
    expect(errorDeDestinoDeDespacho('egg_dispatch', null))
      .toBe('operations.dispatchDestinationRequired')
    expect(errorDeDestinoDeDespacho('egg_dispatch', undefined))
      .toBe('operations.dispatchDestinationRequired')
    expect(errorDeDestinoDeDespacho('egg_dispatch', { hatchery_params: [] }))
      .toBe('operations.dispatchDestinationRequired')
    expect(errorDeDestinoDeDespacho('egg_dispatch', { hatchery_params: [{}], transport_id: 1 }))
      .toBe('operations.dispatchDestinationRequired')
  })

  it('DEC10-02 · planta incubadora sin transporte ⇒ clave del transporte', () => {
    expect(errorDeDestinoDeDespacho('egg_dispatch', { destination_hatchery_id: 1 }))
      .toBe('operations.dispatchTransportRequired')
    expect(errorDeDestinoDeDespacho('egg_dispatch', { destination_hatchery_id: 1, transport_id: 0 }))
      .toBe('operations.dispatchTransportRequired')
    expect(errorDeDestinoDeDespacho('egg_dispatch', { destination_hatchery_id: 1, transport_id: null }))
      .toBe('operations.dispatchTransportRequired')
  })

  it('DEC10-03 · planta incubadora con transporte ⇒ sin error', () => {
    expect(errorDeDestinoDeDespacho('egg_dispatch', { destination_hatchery_id: 1, transport_id: 3 }))
      .toBeNull()
  })

  it('DEC10-04 · granja como destino, sin transporte ⇒ sin error (transporte opcional)', () => {
    expect(errorDeDestinoDeDespacho('egg_dispatch', { destination_farm_id: 5 })).toBeNull()
    expect(errorDeDestinoDeDespacho('egg_dispatch', { destination_farm_id: 5, transport_id: null }))
      .toBeNull()
    expect(errorDeDestinoDeDespacho('egg_dispatch', { destination_farm_id: 5, transport_id: 2 }))
      .toBeNull()
  })

  it('DEC10-05 · formato anterior: incubadora en hatchery_params[0] ⇒ exige transporte', () => {
    expect(errorDeDestinoDeDespacho('egg_dispatch', {
      hatchery_params: [{ incubator_id: 11 }],
    })).toBe('operations.dispatchTransportRequired')
    expect(errorDeDestinoDeDespacho('egg_dispatch', {
      hatchery_params: [{ incubator_id: 11 }], transport_id: 3,
    })).toBeNull()
  })

  it('DEC10-06 · ningún otro tipo de evento tiene esta regla', () => {
    for (const eventType of ['egg_collection', 'incubation_load', 'transfer_to_hatcher', 'chick_dispatch']) {
      expect(errorDeDestinoDeDespacho(eventType, {}), eventType).toBeNull()
      expect(errorDeDestinoDeDespacho(eventType, {
        destination_hatchery_id: 1,
      }), eventType).toBeNull()
      expect(errorDeDestinoDeDespacho(eventType, null), eventType).toBeNull()
    }
    expect(errorDeDestinoDeDespacho(null, {})).toBeNull()
    expect(errorDeDestinoDeDespacho(undefined, {})).toBeNull()
  })

  it('DEC10-07 · ids 0/NaN/null/undefined no cuentan como destino declarado', () => {
    for (const planta of [0, '0', Number.NaN, null, undefined, '', 'abc']) {
      expect(errorDeDestinoDeDespacho('egg_dispatch', {
        destination_hatchery_id: planta as any,
      }), `destination_hatchery_id=${String(planta)}`).toBe('operations.dispatchDestinationRequired')
      expect(errorDeDestinoDeDespacho('egg_dispatch', {
        destination_hatchery_id: planta as any, destination_farm_id: planta as any,
      }), `ambos=${String(planta)}`).toBe('operations.dispatchDestinationRequired')
    }
    // Una planta válida con transporte inválido sigue siendo «falta el transporte».
    expect(errorDeDestinoDeDespacho('egg_dispatch', {
      destination_hatchery_id: 1, transport_id: Number.NaN,
    })).toBe('operations.dispatchTransportRequired')
  })
})

// ══════════════════════════════════════════════════════════════════════════════
//  Asistente real (jsdom)
// ══════════════════════════════════════════════════════════════════════════════

const montar = () => render(
  <MemoryRouter initialEntries={['/operations/new']}>
    <ToastProvider><OperationFormPage /></ToastProvider>
  </MemoryRouter>)

const elegirEnSelector = async (boton: RegExp, opcion: RegExp) => {
  const botones = await screen.findAllByRole('button', { name: boton })
  fireEvent.click(botones[0])
  const opciones = await screen.findAllByRole('button', { name: opcion })
  fireEvent.click(opciones[0])
}

/** Los selectores de destino comparten placeholder con los de la etapa: se ubican por etiqueta. */
const selectorDeEtiqueta = (etiqueta: RegExp): HTMLElement => {
  const label = Array.from(document.querySelectorAll('label'))
    .find((l) => etiqueta.test((l.textContent || '').trim()))
  expect(label, `etiqueta ${etiqueta}`).toBeTruthy()
  const boton = label!.parentElement?.querySelector('button')
  expect(boton, `selector de «${etiqueta}»`).toBeTruthy()
  return boton as HTMLElement
}

const elegirEnSelectorDeEtiqueta = async (etiqueta: RegExp, opcion: RegExp) => {
  fireEvent.click(selectorDeEtiqueta(etiqueta))
  const opciones = await screen.findAllByRole('button', { name: opcion })
  fireEvent.click(opciones[0])
}

/** «Tipo de destino» es un `<select>` sin `name`; se ubica por su etiqueta. */
const elegirTipoDeDestino = async (opcion: RegExp) => {
  const etiqueta = await screen.findByText(/^Tipo de destino$/)
  const select = etiqueta.parentElement?.querySelector('select') as HTMLSelectElement | null
  expect(select, 'selector «Tipo de destino»').toBeTruthy()
  const elegida = Array.from(select!.options).find((o) => opcion.test((o.textContent || '').trim()))
  expect(elegida, `opción ${opcion}`).toBeTruthy()
  fireEvent.change(select!, { target: { value: elegida!.value } })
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

const intentarGuardarYVerMensaje = async (texto: string) => {
  fireEvent.click(await screen.findByRole('button', { name: /common\.save/ }))
  await waitFor(() => expect(screen.getByText(texto)).toBeTruthy())
  expect(post).not.toHaveBeenCalled()
}

const despachoDeHuevos = async () => {
  montar()
  await abrirEvento(/Progenitoras — Producción/, /egg_dispatch/)
  await elegirEnSelector(/Seleccionar lote/, /L-GP-2099-02/)
}

const etiquetas = () => Array.from(document.querySelectorAll('label'))
const etiquetaConMarca = (texto: RegExp) =>
  etiquetas().find((l) => texto.test((l.textContent || '').trim()))

describe('DEC-11 · el destino del despacho de huevos es la planta incubadora o una granja', () => {
  it('DEC11-01 · el selector de destino lista PLANTAS y no hay selector de máquina', async () => {
    await despachoDeHuevos()
    // El destino por omisión es la planta incubadora.
    const etiqueta = etiquetaConMarca(/^Planta incubadora destino \*/)
    expect(etiqueta, 'etiqueta «Planta incubadora destino *»').toBeTruthy()
    expect(etiqueta!.querySelector('span[aria-hidden="true"]')?.textContent).toBe(' *')
    expect(etiquetaConMarca(/^Incubadora destino/), 'sin etiqueta de máquina').toBeFalsy()

    fireEvent.click(selectorDeEtiqueta(/^Planta incubadora destino/))
    const opciones = (await screen.findAllByRole('button')).map((b) => (b.textContent || '').trim())
    expect(opciones).toContain('Planta Norte (PN)')
    expect(opciones).toContain('Planta Sur (PS)')
    expect(opciones.some((t) => /Incubadora (Uno|Sur)|Nacedora Uno/.test(t)),
      'ninguna máquina como destino').toBe(false)
  })

  it('DEC11-02 · con planta y transporte el POST lleva destination_hatchery_id y transport_id, sin incubator_id', async () => {
    await despachoDeHuevos()
    await elegirEnSelectorDeEtiqueta(/^Planta incubadora destino/, /Planta Norte/)
    await elegirEnSelector(/Seleccionar transporte/, /ABC-123/)
    const payload = await guardar()
    expect(payload.destination_hatchery_id).toBe(1)
    expect(typeof payload.destination_hatchery_id).toBe('number')
    expect(payload.transport_id).toBe(1)
    expect(JSON.stringify(payload.hatchery_params ?? [])).not.toContain('incubator_id')
  })

  it('DEC10-08 · sin destino elegido ⇒ sin POST y mensaje del destino', async () => {
    await despachoDeHuevos()
    await intentarGuardarYVerMensaje('Indique el destino del despacho de huevos')
  })

  it('DEC10-09 · planta sin transporte ⇒ sin POST, mensaje del transporte y «Transporte» con asterisco', async () => {
    await despachoDeHuevos()
    await elegirEnSelectorDeEtiqueta(/^Planta incubadora destino/, /Planta Norte/)
    await intentarGuardarYVerMensaje(
      'El transporte es obligatorio cuando los huevos se despachan a una planta incubadora')
    const etiqueta = etiquetaConMarca(/^Transporte \*/)
    expect(etiqueta, 'etiqueta «Transporte *»').toBeTruthy()
    expect(etiqueta!.querySelector('span[aria-hidden="true"]')?.textContent).toBe(' *')
  })

  it('DEC10-10 · «Otro destino (granja)» con granja y sin transporte ⇒ POST con destination_farm_id', async () => {
    await despachoDeHuevos()
    await elegirTipoDeDestino(/Otro destino \(granja\)/)
    await elegirEnSelectorDeEtiqueta(/^Granja destino \*$/, /Granja Norte/)
    const payload = await guardar()
    expect(payload.destination_farm_id).toBe(1)
    expect(payload.destination_hatchery_id ?? null).toBeNull()
  })

  it('DEC11-03 · cambiar de planta a granja limpia la planta del POST', async () => {
    await despachoDeHuevos()
    await elegirEnSelectorDeEtiqueta(/^Planta incubadora destino/, /Planta Norte/)
    // El tipo de destino cambia: el destino anterior deja de ser válido.
    await elegirTipoDeDestino(/Otro destino \(granja\)/)
    await elegirEnSelectorDeEtiqueta(/^Granja destino \*$/, /Granja Norte/)
    const payload = await guardar()
    expect(payload.destination_farm_id).toBe(1)
    expect(payload.destination_hatchery_id).toBeUndefined()
    expect('destination_hatchery_id' in payload).toBe(false)
  })
})

// ══════════════════════════════════════════════════════════════════════════════
//  Detalle (`DEC-11`)
// ══════════════════════════════════════════════════════════════════════════════

function setSession(permissions: string[]) {
  useAuthStore.setState({
    isAuthenticated: true, isLoading: false, token: null,
    user: {
      id: 9, username: 'dec11', first_name: 'D', last_name: '11', email: 'dec11@x.com',
      role_id: 35, view_type: 'web', is_super_admin: false, company_id: 1,
      effective_company_id: 1, permissions,
      company_business_units: ['broiler'], granted_business_units: ['broiler'],
      effective_business_units: ['broiler'],
    } as any,
  })
}

function eventoDespacho(extra: Record<string, any> = {}) {
  return {
    id: 800, lot_id: 8, event_type: 'egg_dispatch', event_date: '2026-12-23',
    status: 'approved', company_id: 1, registered_by_id: 1, version: 1, observations: null,
    bird_movements: [], feed_movements: [], egg_movements: [], evidences: [],
    ...extra,
  }
}

const montarDetalle = () => render(
  <MemoryRouter initialEntries={['/operations/800']}>
    <Routes>
      <Route path="/operations/:id" element={<ToastProvider><OperationDetailPage /></ToastProvider>} />
    </Routes>
  </MemoryRouter>)

describe('DEC-11 · el detalle muestra la planta incubadora destino por nombre', () => {
  it('DEC11-04 · con planta_destino_nombre ⇒ fila «Planta incubadora destino» y el nombre', async () => {
    setSession(['operations:read'])
    get.mockResolvedValue({ data: eventoDespacho({ planta_destino_nombre: 'Planta Norte' }) })
    montarDetalle()
    await screen.findByText(/operations\.eventDetail/)
    expect(await screen.findByText('Planta incubadora destino')).toBeTruthy()
    expect(screen.getByText('Planta Norte')).toBeTruthy()
  })

  it('DEC11-05 · sin planta_destino_nombre ⇒ no se dibuja la fila', async () => {
    setSession(['operations:read'])
    get.mockResolvedValue({ data: eventoDespacho() })
    montarDetalle()
    await screen.findByText(/operations\.eventDetail/)
    expect(screen.queryByText('Planta incubadora destino')).toBeNull()
  })
})
