// ============================================================
// `DEC-12` (ratificada el 22-12-2026) · `RP-S1-04` · `RR-35` — la inspección de transporte,
// en un solo sitio. Espejo en cliente de `INSPECCION_DE_TRANSPORTE` y de
// `inspeccion_de_transporte_con_contenido` / `declara_inspeccion_de_transporte`
// (`backend/app/operations/validators.py`): las tres vías que guardan una inspección —el evento
// `transport_inspection` (filas `inspection_details`) y las claves `transport_*` de `extra_data`
// en la salida de aves (`bird_exit`) y el despacho de huevos (`egg_dispatch`)— comparten seis
// parámetros y un único criterio:
//
//   «Una inspección es válida si trae AL MENOS UN parámetro con valor válido dentro de su rango;
//    un formulario vacío no cuenta como inspección. Ningún campo es obligatorio.»
//
// `SPEC 015 D3` sigue en pie: en la salida y el despacho el transporte es opcional, de modo que
// la operación que no declara ninguna clave `transport_*` no trae inspección y se acepta. El
// servidor sigue siendo la autoridad final: esto solo evita enviar una inspección que él
// rechazaría y no inventa valores.
// ============================================================

/** Las seis claves canónicas (`inspection_details.parameter`) de `DEC-12`. */
export type ClaveDeParametroDeTransporte =
  | 'cage_condition'
  | 'density'
  | 'temperature'
  | 'ventilation'
  | 'hygiene'
  | 'duration_min'

export interface ParametroDeTransporte {
  /** Clave canónica en `inspection_details.parameter`. */
  clave: ClaveDeParametroDeTransporte
  /** Clave con la que viaja en `extra_data` (salida de aves y despacho de huevos). */
  claveExtra: string
  numerico: boolean
  /** Rango admitido `[min, max]`; `null` cuando el parámetro es categórico. */
  rango: readonly [number, number] | null
  /** Clave i18n de la etiqueta y su texto en español. */
  claveI18n: string
  etiqueta: string
  /**
   * Textos de las opciones categóricas (`clave i18n`, texto en español). El género acompaña al
   * parámetro («Bueno» para las jaulas, «Buena» para ventilación e higiene), como hasta ahora.
   */
  opciones?: Record<'good' | 'regular' | 'bad', readonly [string, string]>
  /** Marca de unidad que se muestra como pista en los numéricos. */
  placeholder?: string
}

const OPCIONES_JAULAS: Record<'good' | 'regular' | 'bad', readonly [string, string]> = {
  good: ['operations.good', 'Bueno'],
  regular: ['operations.regular', 'Regular'],
  bad: ['operations.bad', 'Malo'],
}
const OPCIONES_CUALIDAD: Record<'good' | 'regular' | 'bad', readonly [string, string]> = {
  good: ['operations.good', 'Buena'],
  regular: ['operations.regular', 'Regular'],
  bad: ['operations.bad', 'Mala'],
}

/**
 * Los seis parámetros ratificados, en el mismo orden y con los mismos rangos que el validador
 * del servidor (`density` 0–1000, `temperature` 0–50 °C, `duration_min` 0–2880).
 */
export const PARAMETROS_DE_INSPECCION_DE_TRANSPORTE: readonly ParametroDeTransporte[] = [
  {
    clave: 'cage_condition', claveExtra: 'transport_cage_condition', numerico: false, rango: null,
    claveI18n: 'operations.cageCondition', etiqueta: 'Estado de jaulas', opciones: OPCIONES_JAULAS,
  },
  {
    clave: 'density', claveExtra: 'transport_density', numerico: true, rango: [0, 1000],
    claveI18n: 'operations.densityBirdsM2', etiqueta: 'Densidad (aves/m²)',
  },
  {
    clave: 'temperature', claveExtra: 'transport_temperature', numerico: true, rango: [0, 50],
    claveI18n: 'operations.temperature', etiqueta: 'Temperatura (°C)', placeholder: '22',
  },
  {
    clave: 'ventilation', claveExtra: 'transport_ventilation', numerico: false, rango: null,
    claveI18n: 'operations.ventilation', etiqueta: 'Ventilación', opciones: OPCIONES_CUALIDAD,
  },
  {
    clave: 'hygiene', claveExtra: 'transport_hygiene', numerico: false, rango: null,
    claveI18n: 'operations.hygiene', etiqueta: 'Higiene del vehículo', opciones: OPCIONES_CUALIDAD,
  },
  {
    clave: 'duration_min', claveExtra: 'transport_duration_min', numerico: true, rango: [0, 2880],
    claveI18n: 'operations.durationMin', etiqueta: 'Duración viaje (min)', placeholder: '30',
  },
]

/** Mensaje ratificado (`RR-35`), el mismo que devuelve el servidor. */
export const MENSAJE_INSPECCION_DE_TRANSPORTE = 'operations.transportInspectionRequired'
/** Errores de un parámetro suelto (rango admitido y valor no numérico). */
export const MENSAJE_PARAMETRO_FUERA_DE_RANGO = 'operations.transportParamOutOfRange'
export const MENSAJE_PARAMETRO_NO_NUMERICO = 'operations.transportParamNotANumber'

/** Valores de la inspección por clave canónica, con la forma cruda que traiga el formulario. */
export type ValoresDeInspeccionDeTransporte =
  Partial<Record<ClaveDeParametroDeTransporte, unknown>>

/** El campo que la UI dejó vacío: ni `undefined`, ni `null`, ni texto en blanco, ni `NaN`. */
const ausente = (valor: unknown): boolean =>
  valor === undefined
  || valor === null
  || (typeof valor === 'string' && valor.trim() === '')
  || (typeof valor === 'number' && !Number.isFinite(valor))

/** `false` cuando el valor es booleano o una clave desconocida. */
export function esClaveDeParametroDeTransporte(clave: unknown): clave is ClaveDeParametroDeTransporte {
  return PARAMETROS_DE_INSPECCION_DE_TRANSPORTE.some((p) => p.clave === clave)
}

function definicionDe(clave: unknown): ParametroDeTransporte | undefined {
  return PARAMETROS_DE_INSPECCION_DE_TRANSPORTE.find((p) => p.clave === clave)
}

/**
 * El número finito que declara el valor, o `null` si no es un número — mismo criterio que
 * `_numero` del servidor: `NaN`, `inf`, el texto vacío y el texto no numérico no son mediciones.
 */
export function numeroDeParametro(valor: unknown): number | null {
  if (valor === undefined || valor === null || typeof valor === 'boolean') return null
  if (typeof valor === 'number') return Number.isFinite(valor) ? valor : null
  if (typeof valor === 'string') {
    const texto = valor.trim()
    if (texto === '') return null
    const numero = Number(texto)
    return Number.isFinite(numero) ? numero : null
  }
  return null
}

/** ¿El parámetro acredita contenido? Categórico: texto elegido; numérico: dentro de su rango. */
export function parametroDeTransporteValido(clave: unknown, valor: unknown): boolean {
  const definicion = definicionDe(clave)
  if (!definicion) return false
  if (!definicion.rango) return !ausente(valor) && String(valor).trim() !== ''
  const numero = numeroDeParametro(valor)
  if (numero === null) return false
  return numero >= definicion.rango[0] && numero <= definicion.rango[1]
}

/**
 * `DEC-12` — **el** validador de la inspección de transporte en cliente: al menos UNO de los
 * seis parámetros con un valor válido dentro de su rango. Un formulario vacío no cuenta.
 */
export function inspeccionDeTransporteValida(
  valores?: ValoresDeInspeccionDeTransporte | null,
): boolean {
  if (!valores) return false
  return PARAMETROS_DE_INSPECCION_DE_TRANSPORTE
    .some(({ clave }) => parametroDeTransporteValido(clave, valores[clave]))
}

/**
 * Error de un parámetro suelto para la pista en línea: `null` si está vacío o es válido; si no,
 * la clave i18n del problema (texto no numérico o fuera del rango admitido).
 */
export function errorDeParametro(clave: unknown, valor: unknown): string | null {
  const definicion = definicionDe(clave)
  if (!definicion || !definicion.rango || ausente(valor)) return null
  const numero = numeroDeParametro(valor)
  if (numero === null) return MENSAJE_PARAMETRO_NO_NUMERICO
  const [min, max] = definicion.rango
  return numero < min || numero > max ? MENSAJE_PARAMETRO_FUERA_DE_RANGO : null
}

/** Los seis valores canónicos a partir del `extra_data` de la salida y del despacho. */
export function valoresDesdeExtraData(
  extraData?: Record<string, unknown> | null,
): ValoresDeInspeccionDeTransporte {
  const valores: ValoresDeInspeccionDeTransporte = {}
  const extra = extraData && typeof extraData === 'object' ? extraData : {}
  for (const { clave, claveExtra } of PARAMETROS_DE_INSPECCION_DE_TRANSPORTE) {
    if (claveExtra in extra) valores[clave] = extra[claveExtra]
  }
  return valores
}

/**
 * Los seis valores canónicos a partir de las filas `inspection_details` del evento
 * `transport_inspection`: los numéricos viajan como texto en `value` (`value_numeric` si lo
 * trae) y los categóricos como estado elegido en `status`.
 */
export function valoresDesdeDetallesDeInspeccion(
  detalles?: any[] | null,
): ValoresDeInspeccionDeTransporte {
  const valores: ValoresDeInspeccionDeTransporte = {}
  for (const fila of detalles || []) {
    const clave = fila?.parameter
    if (!esClaveDeParametroDeTransporte(clave)) continue
    const definicion = definicionDe(clave)
    if (!definicion) continue
    valores[clave] = definicion.rango
      ? (fila?.value_numeric ?? fila?.value)
      : (fila?.status ?? fila?.value)
  }
  return valores
}

export interface CamposDeInspeccionDeTransporte {
  event_type?: string | null
  extra_data?: Record<string, unknown> | null
  inspection_details?: any[] | null
}

/**
 * ¿El cuerpo trae consigo una inspección de transporte? Espejo de
 * `declara_inspeccion_de_transporte`: filas en `inspection_details` o ALGUNA clave `transport_*`
 * en `extra_data`, **aunque su valor sea nulo**. La salida y el despacho que no declaran ninguna
 * se registran sin inspección (`SPEC 015 D3`: el transporte es opcional).
 */
export function declaraInspeccionDeTransporte(
  campos?: CamposDeInspeccionDeTransporte | null,
): boolean {
  if ((campos?.inspection_details || []).length > 0) return true
  const extra = campos?.extra_data
  if (!extra || typeof extra !== 'object') return false
  return PARAMETROS_DE_INSPECCION_DE_TRANSPORTE.some(({ claveExtra }) => claveExtra in extra)
}

/**
 * `DEC-12` · `RR-35` — compuerta del asistente antes del POST. Devuelve la clave i18n del
 * mensaje ratificado, o `null` si el envío puede viajar:
 *
 *   · `transport_inspection`: el evento **es** la inspección — exige ≥1 parámetro válido;
 *   · `bird_exit` y `egg_dispatch`: solo se valida si la operación declara una inspección.
 */
export function errorDeInspeccionDeTransporte(
  campos?: CamposDeInspeccionDeTransporte | null,
): string | null {
  const tipo = campos?.event_type
  if (tipo === 'transport_inspection') {
    const valores = valoresDesdeDetallesDeInspeccion(campos?.inspection_details)
    return inspeccionDeTransporteValida(valores) ? null : MENSAJE_INSPECCION_DE_TRANSPORTE
  }
  if (tipo === 'bird_exit' || tipo === 'egg_dispatch') {
    if (!declaraInspeccionDeTransporte(campos)) return null
    const valores = valoresDesdeExtraData(campos?.extra_data)
    return inspeccionDeTransporteValida(valores) ? null : MENSAJE_INSPECCION_DE_TRANSPORTE
  }
  return null
}

/**
 * Regla de UI (`DEC-12`): si la persona no llenó ningún parámetro, las claves `transport_*` **no
 * viajan** en `extra_data`. Así la operación no «declara» una inspección vacía y el transporte
 * sigue siendo opcional en la salida y el despacho. Las claves con un valor escrito —aunque sea
 * inválido— se conservan: la compuerta es la que bloquea el envío.
 */
export function sinParametrosVaciosDeInspeccion(
  extraData?: Record<string, unknown> | null,
): Record<string, unknown> | undefined {
  if (!extraData || typeof extraData !== 'object') return undefined
  const limpio: Record<string, unknown> = {}
  for (const [clave, valor] of Object.entries(extraData)) {
    const esDeInspeccion = PARAMETROS_DE_INSPECCION_DE_TRANSPORTE
      .some((p) => p.claveExtra === clave)
    if (esDeInspeccion && ausente(valor)) continue
    limpio[clave] = valor
  }
  return limpio
}
