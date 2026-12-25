/**
 * `B2` · `DEC-04` (`RR-37`, ratificada por la propietaria el 23-12-2026) — la máquina de la
 * planta en la «Carga de incubación» y en la «Transferencia a nacedora».
 *
 * Decisión ratificada: para registros NUEVOS, la carga exige incubadora y la transferencia exige
 * nacedora; el servidor responde 400 con la regla `RR-37` y los mensajes exactos
 * «Seleccione la incubadora de la planta para registrar la carga de incubación» y
 * «Seleccione la nacedora de la planta para registrar la transferencia a nacedora».
 * Considera cumplido que al menos una fila de `hatchery_params` declare la máquina del tipo
 * correcto (`incubator_id` / `hatcher_id`) y que toda fila con cantidad > 0 la declare;
 * incubadora y nacedora NO son intercambiables.
 *
 * Aquí se prueba el espejo en el asistente:
 *
 *   · `errorDeMaquinaObligatoria` (función pura) devuelve la clave i18n o `null`;
 *   · la compuerta de envío corre después de las de cantidad (`HS1-B1..B4`) y bloquea el POST;
 *   · el campo se marca como obligatorio con la convención del formulario (`{/*REQ*}{' '}*`);
 *   · ningún otro evento cambia: el despacho de huevos conserva su «Incubadora destino» opcional
 *     y la inspección de incubadora no exige máquina.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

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
import { errorDeMaquinaObligatoria } from '../operationPayload'

const LOTE_HAT = { id: 30, lot_code: 'L-HAT-DEC04', bird_type: 'hatchery', farm_id: 1, house_id: 80, status: 'active' }
const LOTE_PRODUCCION = { id: 8, lot_code: 'L-GP-2099-02', farm_id: 1, house_id: 55, status: 'active' }
const GALPON_80 = { id: 80, name: 'Galpón 80', farm_id: 1, capacity: 100000 }
const GALPON_55 = { id: 55, name: 'Galpón 55', farm_id: 1, capacity: 5000 }
const PLANTA_NORTE = { id: 1, name: 'Planta Norte', code: 'PN', farm_id: 1 }
const PLANTA_SUR = { id: 2, name: 'Planta Sur', code: 'PS', farm_id: 1 }
const INCUBADORA_UNO = { id: 11, name: 'Incubadora Uno', code: 'INC-1', hatchery_id: 1 }
const INCUBADORA_SUR = { id: 13, name: 'Incubadora Sur', code: 'INC-3', hatchery_id: 2 }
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
    if (url.startsWith('/lots')) return Promise.resolve({ data: [LOTE_HAT, LOTE_PRODUCCION] })
    if (url.startsWith('/masters/farms')) return Promise.resolve({ data: [PLANTA_NORTE] })
    if (url.startsWith('/masters/houses')) return Promise.resolve({ data: [GALPON_80, GALPON_55] })
    if (url.startsWith('/masters/hatcheries')) return Promise.resolve({ data: [PLANTA_NORTE, PLANTA_SUR] })
    if (url.startsWith('/masters/incubators')) return Promise.resolve({ data: [INCUBADORA_UNO, INCUBADORA_SUR] })
    if (url.startsWith('/masters/hatchers')) return Promise.resolve({ data: [NACEDORA_UNO] })
    if (url.startsWith('/masters/transports')) return Promise.resolve({ data: [{ id: 1, name: 'Camión', plate: 'ABC-123' }] })
    if (url.startsWith('/sap/references')) return Promise.resolve({ data: { references: [] } })
    return Promise.resolve({ data: [] })
  })
  post.mockResolvedValue({ data: { id: 999 } })
})

// ══════════════════════════════════════════════════════════════════════════════
//  `DEC-04` · `RR-37` — función pura (espejo del servidor)
// ══════════════════════════════════════════════════════════════════════════════

describe('DEC-04 · errorDeMaquinaObligatoria (puro)', () => {
  it('DEC04-01 · carga sin incubadora (vacío, 0, undefined, NaN) ⇒ clave de la incubadora', () => {
    for (const incubadora of [undefined, null, '', 0, '0', Number.NaN, 'abc']) {
      expect(errorDeMaquinaObligatoria({
        event_type: 'incubation_load',
        hatchery_params: [{ incubator_id: incubadora, quantity_loaded: 500 }],
      }), `incubator_id=${String(incubadora)}`).toBe('operations.incubatorRequiredForLoad')
    }
    expect(errorDeMaquinaObligatoria({ event_type: 'incubation_load' }))
      .toBe('operations.incubatorRequiredForLoad')
    expect(errorDeMaquinaObligatoria({ event_type: 'incubation_load', hatchery_params: [] }))
      .toBe('operations.incubatorRequiredForLoad')
    expect(errorDeMaquinaObligatoria({ event_type: 'incubation_load', hatchery_params: [{}] }))
      .toBe('operations.incubatorRequiredForLoad')
  })

  it('DEC04-02 · carga con incubadora válida ⇒ sin error; una nacedora NO sustituye a la incubadora', () => {
    expect(errorDeMaquinaObligatoria({
      event_type: 'incubation_load',
      hatchery_params: [{ incubator_id: 11, quantity_loaded: 500 }],
    })).toBeNull()
    expect(errorDeMaquinaObligatoria({
      event_type: 'incubation_load',
      hatchery_params: [{ incubator_id: 11 }],
    })).toBeNull()
    expect(errorDeMaquinaObligatoria({
      event_type: 'incubation_load',
      hatchery_params: [{ hatcher_id: 21, quantity_loaded: 500 }],
    })).toBe('operations.incubatorRequiredForLoad')
  })

  it('DEC04-03 · transferencia sin nacedora ⇒ clave de la nacedora; con nacedora ⇒ sin error', () => {
    expect(errorDeMaquinaObligatoria({
      event_type: 'transfer_to_hatcher',
      hatchery_params: [{ quantity_transferred: 850 }],
    })).toBe('operations.hatcherRequiredForTransfer')
    expect(errorDeMaquinaObligatoria({ event_type: 'transfer_to_hatcher' }))
      .toBe('operations.hatcherRequiredForTransfer')
    expect(errorDeMaquinaObligatoria({
      event_type: 'transfer_to_hatcher',
      // La incubadora no sustituye a la nacedora.
      hatchery_params: [{ incubator_id: 11, quantity_transferred: 850 }],
    })).toBe('operations.hatcherRequiredForTransfer')
    expect(errorDeMaquinaObligatoria({
      event_type: 'transfer_to_hatcher',
      hatchery_params: [{ hatcher_id: 21, quantity_transferred: 850 }],
    })).toBeNull()
  })

  it('DEC04-04 · toda fila con cantidad > 0 declara la máquina; una fila en cero no exime', () => {
    expect(errorDeMaquinaObligatoria({
      event_type: 'incubation_load',
      hatchery_params: [{ incubator_id: 11, quantity_loaded: 500 }, { quantity_loaded: 200 }],
    })).toBe('operations.incubatorRequiredForLoad')
    expect(errorDeMaquinaObligatoria({
      event_type: 'incubation_load',
      hatchery_params: [{ incubator_id: 11, quantity_loaded: 500 }, { quantity_loaded: 0 }],
    })).toBeNull()
    expect(errorDeMaquinaObligatoria({
      event_type: 'incubation_load',
      // Ninguna fila declara la máquina: la fila en cero no exime.
      hatchery_params: [{ incubator_id: 11, quantity_loaded: 0 }],
    })).toBeNull()
    expect(errorDeMaquinaObligatoria({
      event_type: 'incubation_load',
      hatchery_params: [{ quantity_loaded: 0 }],
    })).toBe('operations.incubatorRequiredForLoad')
  })

  it('DEC04-05 · ningún otro evento tiene esta regla (despacho de huevos e inspección incluidas)', () => {
    const otros = [
      'egg_dispatch', 'hatchery_inspection', 'egg_reception_hatchery',
      'egg_reception_classification', 'ovoscopy', 'birth_registration', 'chick_dispatch',
    ]
    for (const event_type of otros) {
      expect(errorDeMaquinaObligatoria({ event_type, hatchery_params: [{ quantity_loaded: 10 }] }),
        event_type).toBeNull()
      expect(errorDeMaquinaObligatoria({ event_type }), event_type).toBeNull()
    }
    expect(errorDeMaquinaObligatoria(null)).toBeNull()
    expect(errorDeMaquinaObligatoria(undefined)).toBeNull()
  })
})

// ══════════════════════════════════════════════════════════════════════════════
//  i18n de los dos mensajes ratificados
// ══════════════════════════════════════════════════════════════════════════════

describe('DEC-04 · mensajes ratificados en español e inglés', () => {
  it('DEC04-06 · las claves existen en es y en; el texto en español es el ratificado', () => {
    for (const idioma of ['es', 'en']) {
      const ruta = resolve(__dirname, `../../../../public/locales/${idioma}/translation.json`)
      const dict = JSON.parse(readFileSync(ruta, 'utf8'))
      for (const clave of ['incubatorRequiredForLoad', 'hatcherRequiredForTransfer']) {
        expect(dict.operations?.[clave], `${idioma}.operations.${clave}`).toBeTruthy()
      }
    }
    const es = JSON.parse(readFileSync(
      resolve(__dirname, '../../../../public/locales/es/translation.json'), 'utf8'))
    expect(es.operations.incubatorRequiredForLoad).toBe(
      'Seleccione la incubadora de la planta para registrar la carga de incubación')
    expect(es.operations.hatcherRequiredForTransfer).toBe(
      'Seleccione la nacedora de la planta para registrar la transferencia a nacedora')
  })
})

// ══════════════════════════════════════════════════════════════════════════════
//  Asistente real (jsdom): compuerta antes del POST
// ══════════════════════════════════════════════════════════════════════════════

const montar = () => render(
  <MemoryRouter initialEntries={['/operations/new']}>
    <ToastProvider><OperationFormPage /></ToastProvider>
  </MemoryRouter>)

const porNombre = (nombre: string) =>
  document.querySelector(`[name="${nombre}"]`) as HTMLElement | null
const cambio = (nombre: string, valor: string) => {
  const el = porNombre(nombre)
  expect(el, `campo ${nombre}`).toBeTruthy()
  fireEvent.change(el!, { target: { value: valor } })
}

const elegirEnSelector = async (boton: RegExp, opcion: RegExp) => {
  const botones = await screen.findAllByRole('button', { name: boton })
  fireEvent.click(botones[0])
  const opciones = await screen.findAllByRole('button', { name: opcion })
  fireEvent.click(opciones[0])
}

/**
 * `DEC-11` / `DEC-10` (`RR-40` / `RR-41`): el selector del destino del despacho de huevos se ubica
 * por su etiqueta —su placeholder coincide con el de los selectores de la etapa—.
 */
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

const intentarGuardarYVerMensaje = async (clave: string) => {
  fireEvent.click(await screen.findByRole('button', { name: /common\.save/ }))
  await waitFor(() => expect(screen.getByText(clave)).toBeTruthy())
  expect(post).not.toHaveBeenCalled()
}

/** Elige la planta (primer selector) y luego el lote: el selector de planta limpia el lote. */
const elegirPlantaYLote = async (planta: RegExp, lote: RegExp) => {
  await elegirEnSelector(/Seleccionar incubadora/, planta)
  await elegirEnSelector(/Seleccionar lote/, lote)
}

const cargaDeIncubacion = async (lote: RegExp = /L-HAT-DEC04/) => {
  montar()
  await abrirEvento(/^Incubadora/, /incubation_load/)
  await elegirPlantaYLote(/Planta Norte/, lote)
}

const transferenciaANacedora = async () => {
  montar()
  await abrirEvento(/^Incubadora/, /transfer_to_hatcher/)
  await elegirPlantaYLote(/Planta Norte/, /L-HAT-DEC04/)
}

const etiquetas = () => Array.from(document.querySelectorAll('label'))
const etiquetaConMarca = (texto: RegExp) =>
  etiquetas().find((l) => texto.test((l.textContent || '').trim()))

describe('DEC-04 · carga de incubación exige incubadora', () => {
  it('DEC04-07 · carga con cantidad y sin incubadora ⇒ bloqueada con el mensaje y sin POST', async () => {
    await cargaDeIncubacion()
    cambio('hatchery_params.0.quantity_loaded', '500')
    await intentarGuardarYVerMensaje('operations.incubatorRequiredForLoad')
  })

  it('DEC04-08 · carga con incubadora de la planta ⇒ el POST lleva hatchery_params[0].incubator_id', async () => {
    await cargaDeIncubacion()
    cambio('hatchery_params.0.quantity_loaded', '500')
    await elegirEnSelector(/Seleccionar incubadora/, /Incubadora Uno/)
    const payload = await guardar()
    expect(payload.hatchery_params[0].incubator_id).toBe(11)
  })

  it('DEC04-09 · sin cantidad el mensaje sigue siendo el de cantidad (HS1-B1 no se oculta)', async () => {
    await cargaDeIncubacion()
    await intentarGuardarYVerMensaje('operations.loadQuantityRequired')
  })

  it('DEC04-10 · si la planta cambia y limpia la máquina, la compuerta bloquea con el mismo mensaje', async () => {
    await cargaDeIncubacion()
    cambio('hatchery_params.0.quantity_loaded', '500')
    await elegirEnSelector(/Seleccionar incubadora/, /Incubadora Uno/)
    // La planta Sur no tiene esa incubadora: `maquinaCompatible` limpia la selección.
    await elegirEnSelector(/Planta Norte/, /Planta Sur/)
    await elegirEnSelector(/Seleccionar lote/, /L-HAT-DEC04/)
    await intentarGuardarYVerMensaje('operations.incubatorRequiredForLoad')
  })
})

describe('DEC-04 · transferencia a nacedora exige nacedora', () => {
  it('DEC04-11 · transferencia con cantidad y sin nacedora ⇒ bloqueada con el mensaje y sin POST', async () => {
    await transferenciaANacedora()
    cambio('hatchery_params.0.quantity_transferred', '850')
    await intentarGuardarYVerMensaje('operations.hatcherRequiredForTransfer')
  })

  it('DEC04-12 · transferencia con nacedora ⇒ el POST lleva hatchery_params[0].hatcher_id', async () => {
    await transferenciaANacedora()
    cambio('hatchery_params.0.quantity_transferred', '850')
    await elegirEnSelector(/Seleccionar nacedora/, /Nacedora Uno/)
    const payload = await guardar()
    expect(payload.hatchery_params[0].hatcher_id).toBe(21)
  })

  it('DEC04-13 · sin cantidad el mensaje sigue siendo el de cantidad (HS1-B4 no se oculta)', async () => {
    await transferenciaANacedora()
    await intentarGuardarYVerMensaje('operations.transferQuantityRequired')
  })
})

describe('DEC-04 · ningún otro evento cambia', () => {
  it('DEC04-14 · el despacho de huevos con destino declarado se envia sin incubator_id', async () => {
    montar()
    await abrirEvento(/Progenitoras — Producción/, /egg_dispatch/)
    await elegirEnSelector(/Seleccionar lote/, /L-GP-2099-02/)
    // `DEC-11`: el despacho declara su destino en `destination_hatchery_id` (planta incubadora)
    // con transporte obligatorio (`RR-41`); la máquina de la planta ya no es un destino posible,
    // por lo que `hatchery_params` no lleva `incubator_id`.
    await elegirEnSelectorDeEtiqueta(/^Planta incubadora destino/, /Planta Norte/)
    await elegirEnSelector(/Seleccionar transporte/, /ABC-123/)
    const payload = await guardar()
    expect(payload.destination_hatchery_id).toBe(1)
    expect(JSON.stringify(payload.hatchery_params ?? [])).not.toContain('incubator_id')
  })

  it('DEC04-15 · inspección de incubadora sin máquina sigue enviándose (con un parámetro medido)', async () => {
    montar()
    await abrirEvento(/^Incubadora/, /hatchery_inspection/)
    cambio('hatchery_params.0.temperature', '37.6')
    await guardar()
  })
})

describe('DEC-04 · marca visual de obligatorio (convención del formulario)', () => {
  it('DEC04-16 · la carga marca «Incubadora» con el asterisco de obligatorio', async () => {
    await cargaDeIncubacion()
    const etiqueta = etiquetaConMarca(/^Incubadora \*/)
    expect(etiqueta, 'etiqueta «Incubadora *»').toBeTruthy()
    const marca = etiqueta!.querySelector('span[aria-hidden="true"]')
    expect(marca?.textContent).toBe(' *')
  })

  it('DEC04-17 · la transferencia marca «Nacedora» con el asterisco de obligatorio', async () => {
    await transferenciaANacedora()
    const etiqueta = etiquetaConMarca(/^Nacedora \*/)
    expect(etiqueta, 'etiqueta «Nacedora *»').toBeTruthy()
    const marca = etiqueta!.querySelector('span[aria-hidden="true"]')
    expect(marca?.textContent).toBe(' *')
  })

  it('DEC04-18 · el despacho de huevos ya no ofrece una maquina como destino: la etiqueta es «Planta incubadora destino»', async () => {
    montar()
    await abrirEvento(/Progenitoras — Producción/, /egg_dispatch/)
    // `DEC-11`: el destino es una PLANTA incubadora obligatoria (`RR-40`), no una máquina de la
    // planta; la etiqueta del antiguo selector de máquina ya no existe.
    const etiqueta = etiquetaConMarca(/^Planta incubadora destino \*/)
    expect(etiqueta, 'etiqueta «Planta incubadora destino *»').toBeTruthy()
    expect(etiqueta!.querySelector('span[aria-hidden="true"]')?.textContent).toBe(' *')
    expect(etiquetaConMarca(/^Incubadora destino/), 'sin etiqueta de máquina').toBeFalsy()

    // Las opciones del selector son las plantas del catálogo, no las máquinas de la planta.
    fireEvent.click(selectorDeEtiqueta(/^Planta incubadora destino/))
    const opciones = (await screen.findAllByRole('button')).map((b) => (b.textContent || '').trim())
    expect(opciones).toContain('Planta Norte (PN)')
    expect(opciones).toContain('Planta Sur (PS)')
    expect(opciones.some((t) => /Incubadora (Uno|Sur)|Nacedora Uno/.test(t)),
      'ninguna máquina como destino').toBe(false)
  })
})
