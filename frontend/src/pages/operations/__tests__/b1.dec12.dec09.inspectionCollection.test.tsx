/**
 * `B1` · `DEC-12` (inspección de transporte, `RR-35`) y `DEC-09` (recolección de huevos,
 * `RR-36`) — decisiones ratificadas por la propietaria el 22-12-2026
 * (`audit/ga-breeder-hatchery-owner-decisions-uat-recovery-04/RATIFICACION_PROPIETARIA.md`,
 * `FICHAS_CONSOLIDADAS_V2.md`). El backend ya las implementa en
 * `backend/app/operations/validators.py`; aquí se prueba el espejo en el asistente:
 *
 *   · un solo validador y un solo componente para la inspección de transporte (salida de aves,
 *     despacho de huevos y evento `transport_inspection`);
 *   · ningún campo se hace obligatorio: sin ningún parámetro escrito no viajan claves
 *     `transport_*` (el transporte sigue opcional, `SPEC 015 D3`); con algo escrito pero sin
 *     ningún parámetro válido se bloquea el envío;
 *   · el evento `transport_inspection` ES la inspección: sin ≥1 parámetro válido no viaja;
 *   · una recolección sin ninguna cantidad informada se bloquea en cliente.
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
import TransportInspectionFields from '../TransportInspectionFields'
import { ToastProvider } from '../../../components/Toast'
import {
  PARAMETROS_DE_INSPECCION_DE_TRANSPORTE,
  inspeccionDeTransporteValida,
  errorDeParametro,
  declaraInspeccionDeTransporte,
  errorDeInspeccionDeTransporte,
  sinParametrosVaciosDeInspeccion,
} from '../transportInspection'
import { errorDeRecoleccionSinCantidad } from '../operationPayload'

const LOTE_CON_GALPON = { id: 8, lot_code: 'L-GP-2099-02', farm_id: 1, house_id: 55, status: 'active' }
const GALPON_55 = { id: 55, name: 'Galpón 55', farm_id: 1, capacity: 5000 }
const FARM = { id: 1, name: 'Granja Norte', code: 'GN' }
// `DEC-11`: planta incubadora destino del despacho de huevos.
const PLANTA_NORTE = { id: 1, name: 'Planta Norte', code: 'PN' }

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
    if (url.startsWith('/lots')) return Promise.resolve({ data: [LOTE_CON_GALPON] })
    if (url.startsWith('/masters/farms')) return Promise.resolve({ data: [FARM] })
    if (url.startsWith('/masters/houses')) return Promise.resolve({ data: [GALPON_55] })
    if (url.startsWith('/masters/hatcheries')) return Promise.resolve({ data: [PLANTA_NORTE] })
    if (url.startsWith('/masters/transports')) {
      return Promise.resolve({ data: [{ id: 1, name: 'Camión', plate: 'ABC-123' }] })
    }
    if (url.startsWith('/sap/references')) return Promise.resolve({ data: { references: [] } })
    return Promise.resolve({ data: [] })
  })
  post.mockResolvedValue({ data: { id: 999 } })
})

// ══════════════════════════════════════════════════════════════════════════════
//  `DEC-12` · validador único — espejo de `INSPECCION_DE_TRANSPORTE`
// ══════════════════════════════════════════════════════════════════════════════

describe('DEC-12 · inspeccionDeTransporteValida (≥1 parámetro válido en rango)', () => {
  it('DEC12-01 · formulario vacío no cuenta como inspección', () => {
    expect(inspeccionDeTransporteValida({})).toBe(false)
    expect(inspeccionDeTransporteValida({
      cage_condition: '', density: null, temperature: undefined, ventilation: '',
      hygiene: '', duration_min: Number.NaN,
    })).toBe(false)
  })

  it('DEC12-02 · temperatura 90 °C no es una medición válida', () => {
    expect(inspeccionDeTransporteValida({ temperature: 90 })).toBe(false)
    expect(inspeccionDeTransporteValida({ temperature: '90' })).toBe(false)
    expect(inspeccionDeTransporteValida({ temperature: -1 })).toBe(false)
  })

  it('DEC12-03 · temperatura 22 °C acredita la inspección', () => {
    expect(inspeccionDeTransporteValida({ temperature: 22 })).toBe(true)
    expect(inspeccionDeTransporteValida({ temperature: '22' })).toBe(true)
    expect(inspeccionDeTransporteValida({ temperature: 0 })).toBe(true)
    expect(inspeccionDeTransporteValida({ temperature: 50 })).toBe(true)
  })

  it('DEC12-04 · basta un parámetro categórico con estado elegido', () => {
    expect(inspeccionDeTransporteValida({ cage_condition: 'good' })).toBe(true)
    expect(inspeccionDeTransporteValida({ ventilation: 'regular' })).toBe(true)
    expect(inspeccionDeTransporteValida({ hygiene: 'bad' })).toBe(true)
  })

  it('DEC12-05 · rangos y claves `transport_*` son los ratificados', () => {
    const rangos = Object.fromEntries(
      PARAMETROS_DE_INSPECCION_DE_TRANSPORTE.map((p) => [p.clave, p.rango]),
    )
    expect(rangos.cage_condition).toBeNull()
    expect(rangos.ventilation).toBeNull()
    expect(rangos.hygiene).toBeNull()
    expect(rangos.density).toEqual([0, 1000])
    expect(rangos.temperature).toEqual([0, 50])
    expect(rangos.duration_min).toEqual([0, 2880])
    expect(PARAMETROS_DE_INSPECCION_DE_TRANSPORTE.map((p) => p.claveExtra)).toEqual([
      'transport_cage_condition', 'transport_density', 'transport_temperature',
      'transport_ventilation', 'transport_hygiene', 'transport_duration_min',
    ])
    expect(inspeccionDeTransporteValida({ density: 1001 })).toBe(false)
    expect(inspeccionDeTransporteValida({ density: 12.5 })).toBe(true)
    expect(inspeccionDeTransporteValida({ duration_min: 2881 })).toBe(false)
    expect(inspeccionDeTransporteValida({ duration_min: 30 })).toBe(true)
  })

  it('DEC12-06 · un numérico con texto no es una medición', () => {
    expect(inspeccionDeTransporteValida({ temperature: 'abc' })).toBe(false)
    expect(inspeccionDeTransporteValida({ density: 'doce' })).toBe(false)
  })
})

describe('DEC-12 · errorDeParametro (rango / no numérico)', () => {
  it('DEC12-07 · vacío y válido no son error', () => {
    expect(errorDeParametro('temperature', undefined)).toBeNull()
    expect(errorDeParametro('temperature', Number.NaN)).toBeNull()
    expect(errorDeParametro('temperature', '')).toBeNull()
    expect(errorDeParametro('temperature', 22)).toBeNull()
    expect(errorDeParametro('cage_condition', 'good')).toBeNull()
  })

  it('DEC12-08 · fuera de rango y texto no numérico sí lo son', () => {
    expect(errorDeParametro('temperature', 90)).toBe('operations.transportParamOutOfRange')
    expect(errorDeParametro('density', -1)).toBe('operations.transportParamOutOfRange')
    expect(errorDeParametro('duration_min', 5000)).toBe('operations.transportParamOutOfRange')
    expect(errorDeParametro('temperature', 'abc')).toBe('operations.transportParamNotANumber')
  })
})

describe('DEC-12 · declaraInspeccionDeTransporte (espejo del backend)', () => {
  it('DEC12-09 · una clave transport_* presente declara inspección aunque sea nula', () => {
    expect(declaraInspeccionDeTransporte({ extra_data: { transport_temperature: null } })).toBe(true)
    expect(declaraInspeccionDeTransporte({ extra_data: { transport_density: 12 } })).toBe(true)
    expect(declaraInspeccionDeTransporte({ extra_data: {} })).toBe(false)
    expect(declaraInspeccionDeTransporte({ extra_data: { sap_order_ref: 'OC-1' } })).toBe(false)
    expect(declaraInspeccionDeTransporte({})).toBe(false)
    expect(declaraInspeccionDeTransporte({
      inspection_details: [{ parameter: 'temperature' }],
    })).toBe(true)
  })
})

describe('DEC-12 · errorDeInspeccionDeTransporte (compuerta por tipo de evento)', () => {
  it('DEC12-10 · salida y despacho sin claves transport_* no declaran inspección (transporte opcional)', () => {
    for (const event_type of ['bird_exit', 'egg_dispatch']) {
      expect(errorDeInspeccionDeTransporte({ event_type, extra_data: {} }), event_type).toBeNull()
      expect(errorDeInspeccionDeTransporte({ event_type }), event_type).toBeNull()
    }
  })

  it('DEC12-11 · salida y despacho con un parámetro válido pasan', () => {
    for (const event_type of ['bird_exit', 'egg_dispatch']) {
      expect(errorDeInspeccionDeTransporte({
        event_type, extra_data: { transport_temperature: 22 },
      }), event_type).toBeNull()
      expect(errorDeInspeccionDeTransporte({
        event_type, extra_data: { transport_cage_condition: 'good' },
      }), event_type).toBeNull()
    }
  })

  it('DEC12-12 · declarar inspección sin ningún parámetro válido bloquea el envío', () => {
    for (const event_type of ['bird_exit', 'egg_dispatch']) {
      expect(errorDeInspeccionDeTransporte({
        event_type, extra_data: { transport_temperature: 90 },
      }), event_type).toBe('operations.transportInspectionRequired')
      expect(errorDeInspeccionDeTransporte({
        event_type,
        extra_data: { transport_cage_condition: null, transport_temperature: null },
      }), event_type).toBe('operations.transportInspectionRequired')
    }
  })

  it('DEC12-13 · el evento transport_inspection ES la inspección: sin parámetros válidos no viaja', () => {
    expect(errorDeInspeccionDeTransporte({
      event_type: 'transport_inspection',
      inspection_details: PARAMETROS_DE_INSPECCION_DE_TRANSPORTE.map((p) => ({ parameter: p.clave })),
    })).toBe('operations.transportInspectionRequired')
    expect(errorDeInspeccionDeTransporte({
      event_type: 'transport_inspection', inspection_details: [],
    })).toBe('operations.transportInspectionRequired')
    expect(errorDeInspeccionDeTransporte({
      event_type: 'transport_inspection',
      inspection_details: [{ parameter: 'temperature', value: '22' }],
    })).toBeNull()
    expect(errorDeInspeccionDeTransporte({
      event_type: 'transport_inspection',
      inspection_details: [{ parameter: 'temperature', value: '90' }],
    })).toBe('operations.transportInspectionRequired')
    expect(errorDeInspeccionDeTransporte({
      event_type: 'transport_inspection',
      inspection_details: [{ parameter: 'hygiene', status: 'good' }],
    })).toBeNull()
  })

  it('DEC12-14 · los demás tipos de evento no tienen regla propia aquí', () => {
    expect(errorDeInspeccionDeTransporte({ event_type: 'farm_inspection' })).toBeNull()
  })
})

// ══════════════════════════════════════════════════════════════════════════════
//  `DEC-12` · la purga de claves `transport_*` vacías antes del POST (`F-M3`)
// ══════════════════════════════════════════════════════════════════════════════

describe('DEC-12 · sinParametrosVaciosDeInspeccion (una inspección vacía no declara)', () => {
  it('DEC12-26 · purga las claves transport_* vacías y conserva las demás intactas', () => {
    const limpio = sinParametrosVaciosDeInspeccion({
      transport_temperature: '', transport_density: null,
      transport_cage_condition: 'good', otro: 1,
    })
    expect(limpio).toEqual({ transport_cage_condition: 'good', otro: 1 })
    expect(Object.keys(limpio || {}).sort()).toEqual(['otro', 'transport_cage_condition'])
  })

  it('DEC12-27 · sin claves que purgar devuelve el mismo contenido; NaN y undefined se purgan', () => {
    expect(sinParametrosVaciosDeInspeccion({})).toEqual({})
    expect(sinParametrosVaciosDeInspeccion({
      transport_temperature: Number.NaN, transport_duration_min: undefined,
      transport_hygiene: '   ', transport_ventilation: 'regular',
    })).toEqual({ transport_ventilation: 'regular' })
  })

  it('DEC12-28 · el cero numérico y el texto no vacío son valores informados y se conservan', () => {
    expect(sinParametrosVaciosDeInspeccion({
      transport_temperature: 0, transport_density: '0', transport_cage_condition: 'good',
    })).toEqual({ transport_temperature: 0, transport_density: '0', transport_cage_condition: 'good' })
  })
})

// ══════════════════════════════════════════════════════════════════════════════
//  `DEC-09` · la recolección informa cantidades
// ══════════════════════════════════════════════════════════════════════════════

describe('DEC-09 · errorDeRecoleccionSinCantidad', () => {
  it('DEC09-01 · recolección sin ninguna cantidad informada se bloquea', () => {
    expect(errorDeRecoleccionSinCantidad({
      event_type: 'egg_collection',
      egg_movements: [
        { egg_type: 'fertile' }, { egg_type: 'dirty' }, { egg_type: 'broken' },
        { egg_type: 'infertile' }, { egg_type: 'discarded' },
      ],
    })).toBe('operations.eggCollectionQuantityRequired')
    expect(errorDeRecoleccionSinCantidad({ event_type: 'egg_collection' }))
      .toBe('operations.eggCollectionQuantityRequired')
  })

  it('DEC09-02 · una cantidad informada —incluido el cero explícito— basta', () => {
    expect(errorDeRecoleccionSinCantidad({
      event_type: 'egg_collection',
      egg_movements: [{ egg_type: 'fertile' }, { egg_type: 'dirty', quantity: 120 }],
    })).toBeNull()
    expect(errorDeRecoleccionSinCantidad({
      event_type: 'egg_collection',
      egg_movements: [{ egg_type: 'fertile', quantity: 0 }, { egg_type: 'dirty', quantity: 12 }],
    })).toBeNull()
    expect(errorDeRecoleccionSinCantidad({
      event_type: 'egg_collection',
      egg_movements: [{ egg_type: 'fertile', quantity: 0 }],
    })).toBeNull()
  })

  it('DEC09-03 · otros tipos de evento no pasan por esta regla', () => {
    expect(errorDeRecoleccionSinCantidad({ event_type: 'egg_dispatch', egg_movements: [] })).toBeNull()
    expect(errorDeRecoleccionSinCantidad({ event_type: 'egg_classification', egg_movements: [] }))
      .toBeNull()
  })
})

// ══════════════════════════════════════════════════════════════════════════════
//  i18n de los dos mensajes ratificados
// ══════════════════════════════════════════════════════════════════════════════

describe('DEC-12 / DEC-09 · mensajes en español e inglés', () => {
  it('B1-01 · las claves y sus textos existen en es y en', () => {
    for (const idioma of ['es', 'en']) {
      const ruta = resolve(__dirname, `../../../../public/locales/${idioma}/translation.json`)
      const dict = JSON.parse(readFileSync(ruta, 'utf8'))
      for (const clave of ['transportInspectionRequired', 'eggCollectionQuantityRequired',
        'transportParamOutOfRange', 'transportParamNotANumber']) {
        expect(dict.operations?.[clave], `${idioma}.operations.${clave}`).toBeTruthy()
      }
    }
    const es = JSON.parse(readFileSync(
      resolve(__dirname, '../../../../public/locales/es/translation.json'), 'utf8'))
    expect(es.operations.transportInspectionRequired).toBe(
      'Registre al menos un parámetro de la inspección de transporte con un valor válido '
      + '(estado de jaulas, densidad, temperatura entre 0 y 50 °C, ventilación, higiene o duración)')
    expect(es.operations.eggCollectionQuantityRequired).toBe(
      'Registre la cantidad de al menos un tipo de huevo en la recolección')
  })
})

// ══════════════════════════════════════════════════════════════════════════════
//  Un solo componente para las tres pantallas
// ══════════════════════════════════════════════════════════════════════════════

const registrar = (name: string) => ({ name, onChange: () => {}, onBlur: () => {}, ref: () => {} })

describe('DEC-12 · TransportInspectionFields (componente único)', () => {
  it('DEC12-15 · renderiza los seis parámetros con claves transport_* en salida y despacho', () => {
    render(<TransportInspectionFields modo="extraData" register={registrar as any} />)
    for (const { claveExtra } of PARAMETROS_DE_INSPECCION_DE_TRANSPORTE) {
      expect(
        document.querySelector(`[name="extra_data.${claveExtra}"]`),
        `extra_data.${claveExtra}`,
      ).toBeTruthy()
    }
  })

  it('DEC12-16 · renderiza los seis parámetros como filas inspection_details en el evento', () => {
    render(<TransportInspectionFields modo="evento" register={registrar as any} />)
    PARAMETROS_DE_INSPECCION_DE_TRANSPORTE.forEach(({ clave }, i) => {
      const parametro = document.querySelector(
        `[name="inspection_details.${i}.parameter"]`) as HTMLInputElement | null
      expect(parametro, `inspection_details.${i}.parameter`).toBeTruthy()
      expect(parametro!.value).toBe(clave)
    })
    const filas = PARAMETROS_DE_INSPECCION_DE_TRANSPORTE.length
    expect(document.querySelectorAll('[name$=".value"], [name$=".status"]').length).toBe(filas)
  })

  it('DEC12-17 · el asistente usa el componente compartido en las tres pantallas', () => {
    const fuente = readFileSync(resolve(__dirname, '../OperationFormPage.tsx'), 'utf8')
    expect((fuente.match(/<TransportInspectionFields/g) || []).length).toBe(3)
    // Ya no quedan bloques duplicados que registren las claves `transport_*` a mano.
    expect(fuente).not.toContain("'extra_data.transport_")
  })
})

// ══════════════════════════════════════════════════════════════════════════════
//  Asistente real (jsdom): compuertas antes del POST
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
 * `DEC-11` / `DEC-10` (`RR-40` / `RR-41`): el despacho de huevos declara su destino. El tipo de
 * destino es un `<select>` sin `name`, y los selectores de destino comparten placeholder con los
 * de la etapa; ambos se ubican por su etiqueta.
 */
const elegirTipoDeDestino = async (opcion: RegExp) => {
  const etiqueta = await screen.findByText(/^Tipo de destino$/)
  const select = etiqueta.parentElement?.querySelector('select') as HTMLSelectElement | null
  expect(select, 'selector «Tipo de destino»').toBeTruthy()
  const elegida = Array.from(select!.options).find((o) => opcion.test((o.textContent || '').trim()))
  expect(elegida, `opción ${opcion}`).toBeTruthy()
  fireEvent.change(select!, { target: { value: elegida!.value } })
}

const elegirEnSelectorDeEtiqueta = async (etiqueta: RegExp, opcion: RegExp) => {
  const label = Array.from(document.querySelectorAll('label'))
    .find((l) => etiqueta.test((l.textContent || '').trim()))
  expect(label, `etiqueta ${etiqueta}`).toBeTruthy()
  const boton = label!.parentElement?.querySelector('button')
  expect(boton, `selector de «${etiqueta}»`).toBeTruthy()
  fireEvent.click(boton!)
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

const clavesDeTransporte = (payload: any) =>
  Object.keys(payload?.extra_data || {}).filter((k) => k.startsWith('transport_'))

/**
 * `DEC-11` / `DEC-10` (`RR-40` / `RR-41`): el despacho de huevos declara su destino. Hacia planta
 * incubadora el transporte es obligatorio (`RR-41`); estos casos ya lo eligen.
 */
const despachoAPlantaConTransporte = async () => {
  montar()
  await abrirEvento(/Progenitoras — Producción/, /egg_dispatch/)
  await elegirEnSelector(/Seleccionar lote/, /L-GP-2099-02/)
  await elegirTipoDeDestino(/^Planta incubadora$/)
  await elegirEnSelectorDeEtiqueta(/^Planta incubadora destino \*$/, /Planta Norte/)
  await elegirEnSelector(/Seleccionar transporte/, /ABC-123/)
}

describe('DEC-12 · salida de aves y despacho de huevos (transporte opcional)', () => {
  const salidaConTransporte = async () => {
    montar()
    await abrirEvento(/Progenitoras — Cría/, /bird_exit/)
    await elegirEnSelector(/Seleccionar lote/, /L-GP-2099-02/)
    cambio('bird_movements.0.quantity', '12')
    await elegirEnSelector(/Seleccionar transporte/, /ABC-123/)
  }

  it('DEC12-18 · salida sin tocar la inspección ⇒ no viaja ninguna clave transport_*', async () => {
    await salidaConTransporte()
    const payload = await guardar()
    expect(payload.transport_id).toBe(1)
    expect(clavesDeTransporte(payload)).toEqual([])
  })

  it('DEC12-19 · salida con un parámetro válido ⇒ la clave viaja', async () => {
    await salidaConTransporte()
    cambio('extra_data.transport_temperature', '22')
    const payload = await guardar()
    expect(payload.extra_data.transport_temperature).toBe(22)
    expect(clavesDeTransporte(payload)).toEqual(['transport_temperature'])
  })

  it('DEC12-20 · salida con solo una temperatura inválida ⇒ bloqueada con el mensaje', async () => {
    await salidaConTransporte()
    cambio('extra_data.transport_temperature', '90')
    await intentarGuardarYVerMensaje('operations.transportInspectionRequired')
  })

  it('DEC12-21 · despacho sin tocar la inspección ⇒ no viaja ninguna clave transport_*', async () => {
    await despachoAPlantaConTransporte()
    const payload = await guardar()
    expect(payload.transport_id).toBe(1)
    expect(clavesDeTransporte(payload)).toEqual([])
  })

  it('DEC12-22 · despacho con un categórico elegido ⇒ la clave viaja', async () => {
    await despachoAPlantaConTransporte()
    cambio('extra_data.transport_cage_condition', 'good')
    const payload = await guardar()
    expect(payload.extra_data.transport_cage_condition).toBe('good')
    expect(clavesDeTransporte(payload)).toEqual(['transport_cage_condition'])
  })
})

describe('DEC-12 · evento transport_inspection (el evento ES la inspección)', () => {
  it('DEC12-23 · sin ningún parámetro ⇒ bloqueado con el mensaje y sin POST', async () => {
    montar()
    await abrirEvento(/Progenitoras — Cría/, /transport_inspection/)
    await elegirEnSelector(/Seleccionar lote/, /L-GP-2099-02/)
    await intentarGuardarYVerMensaje('operations.transportInspectionRequired')
  })

  it('DEC12-24 · con temperatura 22 ⇒ viaja la fila inspection_details', async () => {
    montar()
    await abrirEvento(/Progenitoras — Cría/, /transport_inspection/)
    await elegirEnSelector(/Seleccionar lote/, /L-GP-2099-02/)
    // La temperatura es la fila 2 de los seis parámetros ratificados.
    const indice = PARAMETROS_DE_INSPECCION_DE_TRANSPORTE
      .findIndex((p) => p.clave === 'temperature')
    cambio(`inspection_details.${indice}.value`, '22')
    const payload = await guardar()
    expect(payload.house_id).toBe(55)
    expect(payload.inspection_details[indice]).toEqual({ parameter: 'temperature', value: '22' })
  })

  it('DEC12-25 · con temperatura 90 ⇒ bloqueado (fuera del rango ratificado)', async () => {
    montar()
    await abrirEvento(/Progenitoras — Cría/, /transport_inspection/)
    await elegirEnSelector(/Seleccionar lote/, /L-GP-2099-02/)
    const indice = PARAMETROS_DE_INSPECCION_DE_TRANSPORTE
      .findIndex((p) => p.clave === 'temperature')
    cambio(`inspection_details.${indice}.value`, '90')
    await intentarGuardarYVerMensaje('operations.transportInspectionRequired')
  })
})

describe('DEC-09 · recolección de huevos informa cantidades', () => {
  it('DEC09-04 · recolección sin ninguna cantidad ⇒ bloqueada con el mensaje y sin POST', async () => {
    montar()
    await abrirEvento(/Progenitoras — Producción/, /egg_collection/)
    await elegirEnSelector(/Seleccionar lote/, /L-GP-2099-02/)
    await intentarGuardarYVerMensaje('operations.eggCollectionQuantityRequired')
  })

  it('DEC09-05 · recolección con una cantidad ⇒ viaja como hasta ahora, sin ceros inventados', async () => {
    montar()
    await abrirEvento(/Progenitoras — Producción/, /egg_collection/)
    await elegirEnSelector(/Seleccionar lote/, /L-GP-2099-02/)
    cambio('egg_movements.1.quantity', '100')
    const payload = await guardar()
    expect(payload.house_id).toBe(55)
    expect(payload.egg_movements).toEqual([{ egg_type: 'dirty', quantity: 100 }])
  })
})

// ══════════════════════════════════════════════════════════════════════════════
//  `DEC-12` · `F-M3` — escribir un parámetro y borrarlo no deja una inspección vacía
// ══════════════════════════════════════════════════════════════════════════════

describe('DEC-12 · borrar el último parámetro escrito no declara una inspección vacía', () => {
  const escribirYborrar = (campo: string, valor: string) => {
    cambio(campo, valor)
    cambio(campo, '')
  }
  const sinMensajeDeBloqueo = () => {
    expect(screen.queryAllByText('operations.transportInspectionRequired')).toEqual([])
  }

  it('DEC12-29 · salida de aves: temperatura 22 borrada ⇒ POST sin claves transport_* y sin bloqueo', async () => {
    montar()
    await abrirEvento(/Progenitoras — Cría/, /bird_exit/)
    await elegirEnSelector(/Seleccionar lote/, /L-GP-2099-02/)
    cambio('bird_movements.0.quantity', '12')
    await elegirEnSelector(/Seleccionar transporte/, /ABC-123/)
    escribirYborrar('extra_data.transport_temperature', '22')
    const payload = await guardar()
    expect(payload.transport_id).toBe(1)
    expect(clavesDeTransporte(payload)).toEqual([])
    expect(payload.extra_data?.transport_temperature).toBeUndefined()
    sinMensajeDeBloqueo()
  })

  it('DEC12-30 · despacho de huevos: temperatura 22 borrada ⇒ POST sin claves transport_* y sin bloqueo', async () => {
    await despachoAPlantaConTransporte()
    escribirYborrar('extra_data.transport_temperature', '22')
    const payload = await guardar()
    expect(payload.transport_id).toBe(1)
    expect(clavesDeTransporte(payload)).toEqual([])
    expect(payload.extra_data?.transport_temperature).toBeUndefined()
    sinMensajeDeBloqueo()
  })
})

