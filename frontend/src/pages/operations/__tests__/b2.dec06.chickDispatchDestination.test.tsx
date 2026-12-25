/**
 * `DEC-06` (fase 1, ratificada el 23-12-2026) · `RR-42` — el destino del despacho de pollitos.
 *
 * Decisión ratificada: el despacho de pollitos declara su GRANJA DESTINO
 * (`destination_farm_id`, una granja propia de la empresa). Sin granja destino el servidor
 * responde 400 con el mensaje «Indique la granja destino del despacho de pollitos».
 *
 * Aquí se prueba:
 *
 *   · `errorDeDestinoDeDespachoDePollitos` (función pura) devuelve la clave i18n o `null`;
 *   · el asistente marca «Granja destino» con el asterisco de obligatorio;
 *   · la compuerta corre antes del POST, con el mensaje ratificado;
 *   · con granja elegida el POST viaja con `destination_farm_id`.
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

/**
 * El diccionario en español se lee del repositorio para que el mensaje ratificado se afirme como
 * TEXTO visible (no como clave): el resto de claves conserva el comportamiento de las pruebas del
 * módulo (`t(clave, textoPorOmision)` ⇒ texto por omisión, si no la clave).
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
    'operations.chickDispatchDestinationRequired',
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
import { ToastProvider } from '../../../components/Toast'
import { useAuthStore } from '../../../stores/auth.store'
import { errorDeDestinoDeDespachoDePollitos } from '../operationPayload'

const LOTE_HAT = { id: 31, lot_code: 'L-HAT-DEC06', bird_type: 'hatchery', status: 'active' }
const GRANJA_NORTE = { id: 1, name: 'Granja Norte', code: 'GN' }
const GRANJA_SUR = { id: 2, name: 'Granja Sur', code: 'GS' }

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
    if (url.startsWith('/masters/farms')) return Promise.resolve({ data: [GRANJA_NORTE, GRANJA_SUR] })
    if (url.startsWith('/masters/houses')) return Promise.resolve({ data: [] })
    if (url.startsWith('/masters/hatcheries')) return Promise.resolve({ data: [] })
    if (url.startsWith('/masters/incubators')) return Promise.resolve({ data: [] })
    if (url.startsWith('/masters/hatchers')) return Promise.resolve({ data: [] })
    if (url.startsWith('/masters/transports')) return Promise.resolve({ data: [{ id: 1, name: 'Camión', plate: 'ABC-123' }] })
    if (url.startsWith('/sap/references')) return Promise.resolve({ data: { references: [] } })
    return Promise.resolve({ data: [] })
  })
  post.mockResolvedValue({ data: { id: 999 } })
  useAuthStore.setState({ user: null, isAuthenticated: false, isLoading: false, token: null })
})

// ══════════════════════════════════════════════════════════════════════════════
//  `DEC-06` · `RR-42` — función pura (espejo del servidor)
// ══════════════════════════════════════════════════════════════════════════════

describe('DEC-06 · errorDeDestinoDeDespachoDePollitos (puro)', () => {
  it('DEC06-01 · despacho de pollitos sin granja destino ⇒ clave del mensaje ratificado', () => {
    expect(errorDeDestinoDeDespachoDePollitos('chick_dispatch', {}))
      .toBe('operations.chickDispatchDestinationRequired')
    expect(errorDeDestinoDeDespachoDePollitos('chick_dispatch', null))
      .toBe('operations.chickDispatchDestinationRequired')
    expect(errorDeDestinoDeDespachoDePollitos('chick_dispatch', undefined))
      .toBe('operations.chickDispatchDestinationRequired')
    expect(errorDeDestinoDeDespachoDePollitos('chick_dispatch', { destination_farm_id: null }))
      .toBe('operations.chickDispatchDestinationRequired')
  })

  it('DEC06-02 · despacho de pollitos con granja destino ⇒ sin error', () => {
    expect(errorDeDestinoDeDespachoDePollitos('chick_dispatch', { destination_farm_id: 1 })).toBeNull()
    expect(errorDeDestinoDeDespachoDePollitos('chick_dispatch', { destination_farm_id: 7 })).toBeNull()
  })

  it('DEC06-03 · ningún otro tipo de evento tiene esta regla', () => {
    for (const eventType of ['mortality_recording', 'egg_dispatch', 'egg_collection', 'birth_registration']) {
      expect(errorDeDestinoDeDespachoDePollitos(eventType, {}), eventType).toBeNull()
      expect(errorDeDestinoDeDespachoDePollitos(eventType, { destination_farm_id: null }), eventType).toBeNull()
    }
    expect(errorDeDestinoDeDespachoDePollitos(null, {})).toBeNull()
    expect(errorDeDestinoDeDespachoDePollitos(undefined, {})).toBeNull()
  })

  it('DEC06-04 · ids 0/NaN/null/undefined no cuentan como granja destino declarada', () => {
    for (const granja of [0, '0', Number.NaN, null, undefined, '', 'abc']) {
      expect(errorDeDestinoDeDespachoDePollitos('chick_dispatch', {
        destination_farm_id: granja as any,
      }), `destination_farm_id=${String(granja)}`).toBe('operations.chickDispatchDestinationRequired')
    }
  })
})

// ══════════════════════════════════════════════════════════════════════════════
//  i18n del mensaje ratificado
// ══════════════════════════════════════════════════════════════════════════════

describe('DEC-06 · mensaje ratificado en español e inglés', () => {
  it('DEC06-04b · la clave existe en es y en; el texto en español es el ratificado (RR-42)', async () => {
    const fs = await import('node:fs')
    const path = await import('node:path')
    const leer = (idioma: string) => JSON.parse(fs.readFileSync(
      path.resolve(__dirname, `../../../../public/locales/${idioma}/translation.json`), 'utf8'))
    const es = leer('es')
    const en = leer('en')
    expect(es.operations?.chickDispatchDestinationRequired, 'es').toBeTruthy()
    expect(en.operations?.chickDispatchDestinationRequired, 'en').toBeTruthy()
    expect(es.operations.chickDispatchDestinationRequired).toBe(
      'Indique la granja destino del despacho de pollitos')
    expect(en.operations.chickDispatchDestinationRequired).toBe(
      'Select the destination farm for the chick dispatch')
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

/** Los selectores de granja comparten placeholder: se ubican por etiqueta. */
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

const etiquetas = () => Array.from(document.querySelectorAll('label'))
const etiquetaConMarca = (texto: RegExp) =>
  etiquetas().find((l) => texto.test((l.textContent || '').trim()))

const despachoDePollitos = async () => {
  montar()
  await abrirEvento(/^Incubadora/, /chick_dispatch/)
  await elegirEnSelector(/Seleccionar lote/, /L-HAT-DEC06/)
}

describe('DEC-06 · el despacho de pollitos exige su granja destino', () => {
  it('DEC06-05 · «Granja destino» lleva el asterisco de obligatorio', async () => {
    await despachoDePollitos()
    const etiqueta = etiquetaConMarca(/^Granja destino \*/)
    expect(etiqueta, 'etiqueta «Granja destino *»').toBeTruthy()
    expect(etiqueta!.querySelector('span[aria-hidden="true"]')?.textContent).toBe(' *')
    // El selector lista las granjas de la empresa.
    fireEvent.click(selectorDeEtiqueta(/^Granja destino/))
    const opciones = (await screen.findAllByRole('button')).map((b) => (b.textContent || '').trim())
    expect(opciones).toContain('Granja Norte (GN)')
    expect(opciones).toContain('Granja Sur (GS)')
  })

  it('DEC06-06 · sin granja destino ⇒ sin POST y mensaje ratificado (RR-42)', async () => {
    await despachoDePollitos()
    await intentarGuardarYVerMensaje('Indique la granja destino del despacho de pollitos')
  })

  it('DEC06-07 · con granja destino ⇒ el POST lleva destination_farm_id', async () => {
    await despachoDePollitos()
    await elegirEnSelectorDeEtiqueta(/^Granja destino/, /Granja Sur/)
    const payload = await guardar()
    expect(payload.destination_farm_id).toBe(2)
    expect(typeof payload.destination_farm_id).toBe('number')
  })
})
