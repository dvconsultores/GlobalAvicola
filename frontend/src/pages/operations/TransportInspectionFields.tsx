// ============================================================
// `DEC-12` (ratificada el 22-12-2026) · `RP-S1-04` — un solo componente para la inspección de
// transporte. Se usa en las tres pantallas que la capturan: la salida de aves (`bird_exit`) y el
// despacho de huevos (`egg_dispatch`), donde los seis parámetros viajan como claves `transport_*`
// de `extra_data`, y el evento `transport_inspection`, donde viajan como filas
// `inspection_details` (`parameter` + `value`/`status`). Los nombres de campo enviados y los
// textos visibles son los de siempre: el componente solo evita que el bloque esté triplicado.
//
// Ningún campo es obligatorio: la compuerta de envío (`errorDeInspeccionDeTransporte`) es la que
// decide si lo escrito acredita una inspección.
// ============================================================
import { useTranslation } from 'react-i18next'
import {
  PARAMETROS_DE_INSPECCION_DE_TRANSPORTE,
  errorDeParametro,
  type ParametroDeTransporte,
} from './transportInspection'

export interface TransportInspectionFieldsProps {
  /**
   * `extraData`: panel de la salida de aves y del despacho de huevos (claves `transport_*`);
   * `evento`: filas `inspection_details` del evento `transport_inspection`.
   */
  modo: 'extraData' | 'evento'
  /** `register` de react-hook-form: el formulario es del asistente, no de este componente. */
  register: any
  /** `watch` de react-hook-form, para la pista en línea del valor fuera de rango. */
  watch?: (nombre: any) => any
  /** Etiqueta de la densidad propia de la pantalla (aves/m² en la salida, huevos/bandeja en el despacho). */
  densidad?: { claveI18n: string; etiqueta: string }
  /** Pista del campo de temperatura (22 en la salida, 18 en el despacho). */
  placeholderTemperatura?: string
}

const CLASE_PANEL = 'w-full h-10 px-2 border border-amber-200 rounded-lg text-sm bg-white'
const CLASE_ETIQUETA = 'text-xs font-medium text-amber-700'
const CLASE_FILA = 'flex-1 h-11 px-3 border border-slate-300 rounded-lg text-sm focus:border-blue-500 outline-none'

/** Los estados categóricos, con el mismo orden y los mismos valores que ya se enviaban. */
const ESTADOS = ['good', 'regular', 'bad'] as const
const EMOJI_DE_ESTADO: Record<string, string> = { good: '✅', regular: '⚠️', bad: '❌' }
const OPCION_GENERICA: Record<string, readonly [string, string]> = {
  good: ['operations.good', 'Bueno'],
  regular: ['operations.regular', 'Regular'],
  bad: ['operations.bad', 'Malo'],
}

export default function TransportInspectionFields({
  modo, register, watch, densidad, placeholderTemperatura,
}: TransportInspectionFieldsProps) {
  const { t } = useTranslation()
  const enPanel = modo === 'extraData'

  const etiquetaDe = (parametro: ParametroDeTransporte) => (
    parametro.clave === 'density' && densidad
      ? t(densidad.claveI18n, densidad.etiqueta)
      : t(parametro.claveI18n, parametro.etiqueta)
  )

  const pistaNumerica = (parametro: ParametroDeTransporte) => {
    if (parametro.clave === 'temperature' && placeholderTemperatura) return placeholderTemperatura
    return parametro.placeholder
  }

  const campoNumerico = (parametro: ParametroDeTransporte, indice: number) => {
    const nombre = enPanel ? `extra_data.${parametro.claveExtra}` : `inspection_details.${indice}.value`
    if (enPanel) {
      return (
        <input type="number" inputMode="decimal" step="0.1"
          min={parametro.rango?.[0]} max={parametro.rango?.[1]}
          {...register(nombre, { valueAsNumber: true })}
          className={CLASE_PANEL} placeholder={pistaNumerica(parametro)} />
      )
    }
    const error = errorDeParametro(parametro.clave, watch?.(nombre))
    return (
      <>
        <input type="number" inputMode="decimal" step="0.1" {...register(nombre)}
          className={CLASE_FILA} placeholder="--" />
        {error && <p className="w-full text-xs text-red-600">{t(error)}</p>}
      </>
    )
  }

  const campoDeEstado = (parametro: ParametroDeTransporte, indice: number) => {
    const nombre = enPanel ? `extra_data.${parametro.claveExtra}` : `inspection_details.${indice}.status`
    const opciones = parametro.opciones ?? OPCION_GENERICA
    return (
      <select {...register(nombre)} className={enPanel ? CLASE_PANEL : CLASE_FILA}>
        <option value="">
          {enPanel ? t('operations.selectType', 'Seleccionar...') : t('operations.selectState', 'Seleccionar...')}
        </option>
        {ESTADOS.map((estado) => {
          const [claveI18n, texto] = enPanel ? opciones[estado] : OPCION_GENERICA[estado]
          const etiqueta = t(claveI18n, texto)
          return (
            <option key={estado} value={estado}>
              {enPanel ? etiqueta : `${EMOJI_DE_ESTADO[estado]} ${etiqueta}`}
            </option>
          )
        })}
      </select>
    )
  }

  const errorDeFila = (parametro: ParametroDeTransporte) => {
    if (!enPanel || !parametro.rango) return null
    const error = errorDeParametro(parametro.clave, watch?.(`extra_data.${parametro.claveExtra}`))
    return error ? <p className="text-xs text-red-600 mt-1">{t(error)}</p> : null
  }

  const cuerpo = PARAMETROS_DE_INSPECCION_DE_TRANSPORTE.map((parametro, indice) => {
    const campo = parametro.numerico
      ? campoNumerico(parametro, indice)
      : campoDeEstado(parametro, indice)
    if (!enPanel) {
      return (
        <div key={parametro.clave} className="flex flex-wrap items-center gap-3">
          <input type="hidden"
            {...register(`inspection_details.${indice}.parameter`)} defaultValue={parametro.clave} />
          <span className="text-sm text-slate-600 w-full sm:w-44 shrink-0">{etiquetaDe(parametro)}</span>
          {campo}
        </div>
      )
    }
    return (
      <div key={parametro.clave}>
        <label className={CLASE_ETIQUETA}>{etiquetaDe(parametro)}</label>
        {campo}
        {errorDeFila(parametro)}
      </div>
    )
  })

  if (!enPanel) return <>{cuerpo}</>

  return (
    <div className="bg-amber-50 border border-amber-100 rounded-lg p-3 space-y-3">
      <p className="text-sm font-semibold text-amber-800">
        {t('operations.transportInspection', 'Inspección del transporte')}
      </p>
      <div className="grid grid-cols-1 gap-3">{cuerpo}</div>
    </div>
  )
}
