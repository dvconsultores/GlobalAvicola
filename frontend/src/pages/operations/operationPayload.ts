/**
 * R-189 (F-01) · Serializador del asistente de operaciones.
 *
 * El formulario puede usar valores cómodos para la UI (p.ej. `[{}]` de arranque o `valueAsNumber`
 * vacío ⇒ `NaN`), pero lo que viaja en el POST debe ser el contrato canónico del API:
 *
 *   · listas sin registros ⇒ `[]` (nunca un objeto vacío accidental);
 *   · números vacíos (`NaN`) ⇒ omitidos (no se inventan valores; la cantidad 0 declarada se conserva);
 *   · filas de aves sin contenido real (solo `sex`/`week_number` por omisión) ⇒ descartadas;
 *   · la referencia SAP se identifica por su **código** (lo que el dominio valida), no por el id de UI.
 */

/** `true` cuando el valor es «no provisto»: vacío, nulo, cadena vacía o número no finito (`NaN`). */
const vacio = (v: unknown): boolean =>
  v === undefined || v === null || v === '' || (typeof v === 'number' && !Number.isFinite(v))

/** Campos que dan «contenido» a una fila de aves; `sex`/`week_number` por omisión no cuentan. */
const CAMPOS_CON_CONTENIDO = [
  'quantity', 'avg_weight', 'sample_size', 'breed_id', 'source_house_id', 'target_house_id',
] as const

/** Registros de almacenamiento con contenido real; sin ninguno ⇒ `[]` (contrato canónico). */
export function serializarAlmacenamientoDeHuevos(registros?: any[] | null): any[] {
  return (registros || []).filter(
    (r) => r && typeof r === 'object' && Object.values(r).some((v) => !vacio(v)),
  )
}

/** Limpia `NaN`/vacíos de cada fila y descarta las que no conservan contenido en `campos`. */
function filasConContenido(filas: any[] | null | undefined, campos: readonly string[]): any[] {
  return (filas || [])
    .map((fila) => {
      if (!fila || typeof fila !== 'object') return fila
      const limpia: Record<string, unknown> = {}
      for (const [clave, valor] of Object.entries(fila)) {
        if (!vacio(valor)) limpia[clave] = valor
      }
      return limpia
    })
    .filter((fila) => {
      if (!fila || typeof fila !== 'object') return false
      return campos.some((campo) => !vacio((fila as Record<string, unknown>)[campo]))
    })
}

/** Filas de aves: limpia `NaN`/vacíos y descarta filas sin contenido real. */
export function serializarMovimientosDeAves(filas?: any[] | null): any[] {
  return filasConContenido(filas, CAMPOS_CON_CONTENIDO)
}

/** Campos que dan «contenido» a una fila de alimento (`F-01d`). */
const CAMPOS_CON_CONTENIDO_ALIMENTO = [
  'feed_type_id', 'week_number', 'quantity_kg', 'sacks_count', 'sap_order_id',
] as const

/** Campos que dan «contenido» a los parámetros de incubadora (`F-01d`); `machine_type` es de UI y no cuenta. */
const CAMPOS_CON_CONTENIDO_INCUBADORA = [
  'hatchery_id', 'incubator_id', 'hatcher_id', 'temperature', 'humidity', 'co2',
  'turning', 'quantity_loaded', 'quantity_transferred',
] as const

/** Movimientos de alimento (`F-01d`): el `[{}]` de arranque del formulario nunca viaja; canónico ⇒ `[]`. */
export function serializarMovimientosDeAlimento(filas?: any[] | null): any[] {
  return filasConContenido(filas, CAMPOS_CON_CONTENIDO_ALIMENTO)
}

/** Parámetros de incubadora (`F-01d`): filas sin contenido real ⇒ descartadas. */
export function serializarParamsDeIncubadora(filas?: any[] | null): any[] {
  return filasConContenido(filas, CAMPOS_CON_CONTENIDO_INCUBADORA)
}

// ============================================================
// `R-220` · A17 (B-38/B-39) — campos de EVENTO anclados a la primera fila viva
// ============================================================

/**
 * La «Semana» o el «Peso prom.» del evento se capturan UNA vez (fila 0 de la UI), pero el
 * submit descarta las filas sin cantidad: si la fila 0 cae, el dato declarado se perdía.
 * Esta canonización re-ancla el valor declarado a la PRIMERA fila superviviente.
 *
 * Sin filas, sin valor declarado, o si la primera fila ya trae el campo ⇒ filas intactas
 * (nunca se inventa contenido).
 */
export function anclarCampoEnPrimeraFila<T extends Record<string, any>>(
  filas: T[],
  campo: string,
  valor: unknown,
): T[] {
  if (filas.length === 0 || vacio(valor)) return filas
  const primera = filas[0] as Record<string, unknown>
  if (!vacio(primera[campo])) return filas
  return [{ ...primera, [campo]: valor } as T, ...filas.slice(1)]
}

// ============================================================
// `R-220` · A16 (B-35 · BR-21) — reglas de nacimiento advertidas en cliente
// ============================================================

/**
 * Valida en cliente las reglas de `birth_registration` que el servidor aplica (BR-21):
 * `mixed` es excluyente con las filas sexadas, y sanos/débiles son obligatorios en la
 * cadena de incubadora. Devuelve la clave i18n del problema, o `null` si es válido.
 * El backend sigue siendo la autoridad final.
 */
export function validarReglasDeNacimiento(datos: {
  bird_movements?: Array<{ quantity?: unknown }> | null
  chicks_healthy?: unknown
  chicks_weak?: unknown
} | null | undefined): string | null {
  const filas = datos?.bird_movements || []
  const cantidad = (i: number) => Number((filas[i] as any)?.quantity || 0)
  const hayMixto = cantidad(2) > 0
  const haySexadas = cantidad(0) > 0 || cantidad(1) > 0
  if (hayMixto && haySexadas) return 'operations.mixedExclusive'
  const completos = [datos?.chicks_healthy, datos?.chicks_weak].every(
    (v) => v !== undefined && v !== null && Number.isFinite(Number(v)),
  )
  if (!completos) return 'operations.chicksRequired'
  return null
}

// ============================================================
// `F6` · obligatorios por operación — paridad cliente-servidor (§4 · `RR-20`..`RR-23`)
// ============================================================

/** Número declarado: vacío/`NaN`/no numérico ⇒ `0` (vacío es ausencia, nunca un cero inventado). */
const numeroDeclarado = (v: unknown): number => {
  if (v === undefined || v === null || v === '') return 0
  const n = Number(v)
  return Number.isFinite(n) ? n : 0
}

/** Id de catálogo declarado: los ids arrancan en 1, así que «presente» es finito y > 0. */
const idDeclarado = (v: unknown): boolean => numeroDeclarado(v) > 0

/** Operaciones cuya cantidad total de aves (`Σ bird_movements[].quantity`) es obligatoria (`BR-01`). */
const EVENTOS_CON_CANTIDAD_OBLIGATORIA = new Set(['mortality_recording', 'cull_recording', 'bird_exit'])

export interface ContextoObligatorios {
  derivedFarmId?: number | null
  /** Galpón derivado del evento (`R-190`): la inspección de granja lo exige (`BR-08`). */
  derivedHouseId?: number | null
}

/**
 * `F6` · espejo en cliente de los obligatorios del servidor: inspección de granja con galpón
 * (`BR-08`), cantidad > 0 en mortalidad/descarte/salida (`BR-01`), litros de agua, peso del
 * pesaje (`RR-20`), vacuna (`RR-21`), medicamento (`RR-22`) y alimento (`RR-23`).
 *
 * Devuelve la clave i18n del primer dato que falta, o `null` si el envío puede viajar.
 * La granja de la inspección se comprueba antes (`operations.farmRequired`). Sin autorrellenar
 * ceros y sin sustituir la autoridad final del backend.
 */
export function validarObligatoriosDeOperacion(
  datos: any,
  contexto: ContextoObligatorios = {},
): string | null {
  const tipo = datos?.event_type
  if (!tipo) return null
  if (tipo === 'farm_inspection' && !contexto.derivedHouseId) return 'operations.eventHouseRequired'
  if (EVENTOS_CON_CANTIDAD_OBLIGATORIA.has(tipo)) {
    const total = (datos?.bird_movements || [])
      .reduce((suma: number, fila: any) => suma + numeroDeclarado(fila?.quantity), 0)
    if (total <= 0) return 'operations.quantityRequired'
  }
  if (tipo === 'water_consumption' && numeroDeclarado(datos?.water_liters) <= 0) {
    return 'operations.waterLitersRequired'
  }
  if (tipo === 'weight_recording'
    && !(datos?.bird_movements || []).some((fila: any) => numeroDeclarado(fila?.avg_weight) > 0)) {
    return 'operations.weightRequired'
  }
  if (tipo === 'vaccination' && !idDeclarado(datos?.vaccine_id)) return 'operations.vaccineRequired'
  // `SPEC 020 §6` · `RR-31`: la vacunación dice con qué lote de vacuna se aplicó.
  if (tipo === 'vaccination' && String(datos?.vaccine_lot_number ?? '').trim() === '') return 'operations.vaccineLotRequired'
  // `RR-32`: la baja y el descarte dicen por qué («Desconocida» es un valor de catálogo, `NULL` no).
  if (tipo === 'mortality_recording' && !idDeclarado(datos?.cause_id)) return 'operations.mortalityCauseRequired'
  if (tipo === 'cull_recording' && !idDeclarado(datos?.cull_cause_id)) return 'operations.cullCauseRequired'
  // `RR-29`: una distribución mueve aves (suma > 0).
  if (tipo === 'bird_distribution') {
    const total = (datos?.bird_movements || [])
      .reduce((suma: number, fila: any) => suma + numeroDeclarado(fila?.quantity), 0)
    if (total <= 0) return 'operations.distributionRequired'
  }
  // `SPEC 021` B1..B4: una operación de incubadora no se guarda vacía.
  const huevos = (tipoDeHuevo?: string) => (datos?.egg_movements || [])
    .filter((fila: any) => !tipoDeHuevo || fila?.egg_type === tipoDeHuevo)
    .reduce((suma: number, fila: any) => suma + Math.max(numeroDeclarado(fila?.quantity), 0), 0)
  const enParametros = (campo: string) => (datos?.hatchery_params || [])
    .reduce((suma: number, fila: any) => suma + numeroDeclarado(fila?.[campo]), 0)
  if (tipo === 'egg_reception_hatchery'
    && numeroDeclarado(datos?.egg_storage_records?.[0]?.eggs_received) <= 0 && huevos('fertile') <= 0) {
    return 'operations.eggsReceivedRequired'
  }
  if ((tipo === 'egg_reception_classification' || tipo === 'ovoscopy') && huevos() <= 0) {
    return 'operations.eggClassRequired'
  }
  if (tipo === 'incubation_load' && enParametros('quantity_loaded') <= 0) return 'operations.loadQuantityRequired'
  if (tipo === 'transfer_to_hatcher' && enParametros('quantity_transferred') <= 0) {
    return 'operations.transferQuantityRequired'
  }
  if (tipo === 'hatchery_inspection') {
    const declarado = (v: unknown) => v !== undefined && v !== null && v !== '' && Number.isFinite(Number(v))
    const medido = (datos?.hatchery_params || []).some((fila: any) =>
      [fila?.temperature, fila?.humidity, fila?.co2].some(declarado))
    if (!medido && String(datos?.observations ?? '').trim() === '') return 'operations.inspectionContentRequired'
  }
  // `RR-28`: una inspección de granja no se guarda completamente vacía.
  if (tipo === 'farm_inspection' && !inspeccionConContenido(datos)) return 'operations.inspectionContentRequired'
  if (tipo === 'medication' && !idDeclarado(datos?.medication_id)) return 'operations.medicationRequired'
  if (tipo === 'feed_registration'
    && !(datos?.feed_movements || []).some((fila: any) => numeroDeclarado(fila?.quantity_kg) > 0)) {
    return 'operations.feedRequired'
  }
  // `RR-33`: toda fila de alimento con kilos nombra su tipo de alimento.
  if (tipo === 'feed_registration'
    && (datos?.feed_movements || []).some((fila: any) => numeroDeclarado(fila?.quantity_kg) > 0 && !idDeclarado(fila?.feed_type_id))) {
    return 'operations.feedTypeRequired'
  }
  // `RP-S1-05B`: el peso promedio (`avg_weight`) no admite negativos ni valores no finitos; el
  // servidor ya lo rechaza y el asistente lo impide antes de enviar. Va al final para no alterar
  // el mensaje ni la prioridad de las reglas anteriores. Vacío (`NaN`/ausente) = peso desconocido
  // (válido) y `0` = peso conocido (válido).
  const pesoInvalido = (filas?: any[] | null): string | null => {
    for (const fila of filas || []) {
      const peso = fila?.avg_weight
      if (typeof peso === 'number' && !Number.isFinite(peso)) {
        // `NaN` (`valueAsNumber` sin valor escrito) = peso desconocido; `Infinity` = valor inválido.
        if (Number.isNaN(peso)) continue
        return 'operations.weightNotANumber'
      }
      if (vacio(peso)) continue // peso desconocido: no es un error de peso
      if (Number(peso) < 0) return 'operations.weightNonNegative'
    }
    return null
  }
  const errorDePeso = pesoInvalido(datos?.bird_movements) ?? pesoInvalido(datos?.egg_movements)
  if (errorDePeso) return errorDePeso
  return null
}

// ============================================================
// `DEC-09` (ratificada el 22-12-2026) · `RP-S1-01` · `RR-36` — la recolección informa cantidades
// ============================================================

/**
 * ¿La fila de huevo **declara** su cantidad? `0` es un dato informado; el campo vacío (que llega
 * como `undefined` tras normalizar `NaN`) no dice nada. Espejo de `cantidad_informada_de_huevo`
 * del servidor, que distingue la fila que omite la clave de la que declara un valor `>= 0`.
 */
const cantidadInformadaDeHuevo = (fila: any): boolean => {
  const cantidad = fila?.quantity
  if (cantidad === undefined || cantidad === null || cantidad === '') return false
  return Number.isFinite(Number(cantidad))
}

/**
 * `DEC-09` · `RR-36`: una recolección de huevos **sin ninguna cantidad informada** no describe
 * una recolección y el servidor la rechaza (`MENSAJE_RECOLECCION_SIN_CANTIDAD`). Devuelve la
 * clave i18n del mensaje, o `null` si el envío puede viajar.
 *
 * Límites ratificados que se respetan aquí: no se inventan ceros para los tipos sin dato, el cero
 * explícito conserva su comportamiento (no se endurece a «al menos una cantidad > 0») y la
 * «jornada sin producción» (`KNOWN_ZERO`) no está ratificada, de modo que no se ofrece ni se
 * exige. Vive aparte de `validarObligatoriosDeOperacion` porque es otra decisión y no altera las
 * reglas ya ratificadas de `F6` §4; el servidor sigue siendo la autoridad final.
 */
export function errorDeRecoleccionSinCantidad(datos: {
  event_type?: string | null
  egg_movements?: any[] | null
} | null | undefined): string | null {
  if (datos?.event_type !== 'egg_collection') return null
  if ((datos?.egg_movements || []).some(cantidadInformadaDeHuevo)) return null
  return 'operations.eggCollectionQuantityRequired'
}

// ============================================================
// `DEC-04` (ratificada el 23-12-2026) · `RR-37` — la máquina de la planta en la carga y
// en la transferencia a nacedora
// ============================================================

/**
 * `DEC-04` · `RR-37`: sólo para registros NUEVOS, la «Carga de incubación» exige incubadora y la
 * «Transferencia a nacedora» exige nacedora — incubadora y nacedora **no** son intercambiables.
 * Espejo de `exigir_maquina_en_las_filas` del servidor: cuenta como cumplido que **al menos una**
 * fila de `hatchery_params` declare la máquina del tipo correcto y que **toda** fila con cantidad
 * mayor que cero la declare (una fila en cero no exime de la máquina).
 *
 * Devuelve la clave i18n del mensaje ratificado, o `null` si el envío puede viajar. Ningún otro
 * evento pasa por esta regla: el despacho de huevos conserva su «Incubadora destino» opcional y
 * la inspección de incubadora no exige máquina (`B1..B4` no cambian). Vive aparte de
 * `validarObligatoriosDeOperacion` para no alterar las reglas ya ratificadas de `F6` §4 y para
 * que la compuerta de cantidad (`HS1-B1`/`HS1-B4`) se evalúe antes; el servidor sigue siendo la
 * autoridad final.
 */
export function errorDeMaquinaObligatoria(datos: {
  event_type?: string | null
  hatchery_params?: any[] | null
} | null | undefined): string | null {
  const tipo = datos?.event_type
  if (tipo !== 'incubation_load' && tipo !== 'transfer_to_hatcher') return null
  const campoMaquina = tipo === 'incubation_load' ? 'incubator_id' : 'hatcher_id'
  const campoCantidad = tipo === 'incubation_load' ? 'quantity_loaded' : 'quantity_transferred'
  const filas = datos?.hatchery_params || []
  const declara = filas.some((fila: any) => idDeclarado(fila?.[campoMaquina]))
  const sinMaquinaConCantidad = filas.some(
    (fila: any) => numeroDeclarado(fila?.[campoCantidad]) > 0 && !idDeclarado(fila?.[campoMaquina]),
  )
  if (declara && !sinMaquinaConCantidad) return null
  return tipo === 'incubation_load'
    ? 'operations.incubatorRequiredForLoad'
    : 'operations.hatcherRequiredForTransfer'
}

// ============================================================
// `DEC-08` / `DEC-13` (ratificadas el 23-12-2026) · `RR-38` — la planta del evento es la del lote
// ============================================================

/**
 * `DEC-08` / `DEC-13` · `RR-38`: el evento de un lote con planta incubadora opera en **su** planta.
 * Espejo de `_exigir_planta_del_evento_igual_a_la_del_lote` del servidor: cuando el lote declara
 * `hatchery_id`, ni la planta elegida en el formulario ni la que declare una fila de
 * `hatchery_params` pueden ser otra —la fila que omite su planta hereda la de su máquina
 * (`DEC-04` · `RR-37`), que el llamador puede pasar en `maquinas` para derivarla igual que el
 * servidor—. Sin planta en el lote no hay nada que contrastar (`null`): los lotes anteriores a la
 * decisión y los tipos que no son de incubadora siguen como estaban.
 *
 * Devuelve la clave i18n del mensaje ratificado, o `null` si el envío puede viajar. Vive aparte de
 * `validarObligatoriosDeOperacion` porque es otra decisión; el servidor sigue siendo la autoridad.
 */
export function errorDePlantaDelLote(datos: {
  lote?: { hatchery_id?: number | null } | null
  plantaSeleccionada?: number | null
  filas?: any[] | null
  /** Catálogos de máquinas (`incubators`+`hatchers`): planta que la máquina declara. */
  maquinas?: Array<{ id?: number | string | null; hatchery_id?: number | null }> | null
} | null | undefined): string | null {
  const plantaDelLote = datos?.lote?.hatchery_id
  if (!idDeclarado(plantaDelLote)) return null
  const delLote = Number(plantaDelLote)
  const plantaDeLaMaquina = (fila: any): unknown => {
    const maquinas = datos?.maquinas || []
    const buscar = (id: unknown) => maquinas.find((m) => idDeclarado(id) && Number(m?.id) === Number(id))
    return buscar(fila?.incubator_id)?.hatchery_id ?? buscar(fila?.hatcher_id)?.hatchery_id
  }
  const plantas: unknown[] = [datos?.plantaSeleccionada]
  for (const fila of datos?.filas || []) {
    // La planta que la fila **efectivamente** tiene: la que declara o la de su máquina.
    plantas.push(fila?.hatchery_id ?? plantaDeLaMaquina(fila))
  }
  for (const planta of plantas) {
    if (!idDeclarado(planta)) continue
    if (Number(planta) !== delLote) return 'operations.plantMismatchLot'
  }
  return null
}

// ============================================================
// `DEC-11` / `DEC-10` (ratificadas el 23-12-2026) · `RR-40` / `RR-41` — el destino del despacho
// de huevos
// ============================================================

/**
 * `DEC-11` / `DEC-10` · `RR-40` / `RR-41`: el despacho de huevos declara su destino —planta
 * incubadora (`destination_hatchery_id`), granja (`destination_farm_id`) o, por el formato
 * anterior, la incubadora de la primera fila de `hatchery_params`— y, cuando el destino es una
 * planta incubadora, el transporte es obligatorio (`RR-41`). Espejo en cliente de las
 * validaciones del servidor: sin destino no hay despacho que describir; con planta, sin
 * transporte tampoco.
 *
 * Devuelve la clave i18n del mensaje ratificado, o `null` si el envío puede viajar. Ningún otro
 * evento pasa por esta regla; el servidor sigue siendo la autoridad final.
 */
export function errorDeDestinoDeDespacho(
  eventType: string | null | undefined,
  valores: {
    destination_hatchery_id?: number | null
    destination_farm_id?: number | null
    transport_id?: number | null
    hatchery_params?: any[] | null
  } | null | undefined,
): string | null {
  if (eventType !== 'egg_dispatch') return null
  const incubadora = valores?.hatchery_params?.[0]?.incubator_id
  const vaAPlanta = idDeclarado(valores?.destination_hatchery_id) || idDeclarado(incubadora)
  if (!vaAPlanta && !idDeclarado(valores?.destination_farm_id)) {
    return 'operations.dispatchDestinationRequired'
  }
  if (vaAPlanta && !idDeclarado(valores?.transport_id)) return 'operations.dispatchTransportRequired'
  return null
}

// ============================================================
// `DEC-06` (fase 1) · `RR-42` — el destino del despacho de pollitos
// ============================================================

/**
 * `DEC-06` / `RR-42`: el despacho de pollitos declara su granja destino —una granja propia de la
 * empresa, `destination_farm_id`—. Espejo en cliente de la validación del servidor: sin granja
 * destino no hay despacho de pollitos que describir. El mensaje ratificado es el mismo en ambos
 * lados.
 *
 * Devuelve la clave i18n del mensaje ratificado, o `null` si el envío puede viajar. Ningún otro
 * evento pasa por esta regla; el servidor sigue siendo la autoridad final.
 */
export function errorDeDestinoDeDespachoDePollitos(
  eventType: string | null | undefined,
  valores: { destination_farm_id?: number | null } | null | undefined,
): string | null {
  if (eventType !== 'chick_dispatch') return null
  if (!idDeclarado(valores?.destination_farm_id)) {
    return 'operations.chickDispatchDestinationRequired'
  }
  return null
}

/**
 * `RR-28`: ¿la inspección de granja trae algo sustantivo? Un valor numérico, una condición de cama,
 * notas, un equipo observado o una observación general. Los valores por defecto de la UI no cuentan.
 */
export function inspeccionConContenido(datos: any): boolean {
  const conTexto = (v: unknown) => typeof v === 'string' && v.trim() !== ''
  const numero = (v: unknown) => v !== null && v !== undefined && v !== '' && !Number.isNaN(Number(v))
  if (conTexto(datos?.observations)) return true
  return (datos?.house_inspections || []).some((h: any) =>
    numero(h?.temperature) || numero(h?.humidity) || conTexto(h?.litter_condition)
    || conTexto(h?.litter_notes) || conTexto(h?.equipment_notes)
    || (h?.equipment_items || []).some((e: any) => conTexto(e?.observation)))
}

// ============================================================
// `R-206` · vacíos del asistente — «cadena vacía de un opcional» ⇒ ausencia
// ============================================================

/**
 * `''` ⇒ ausencia, recursivo (objetos y arrays). Conserva lo declarado — texto,
 * números (incluido el cero) y `null`—; las claves que quedan ausentes se **omiten**
 * (el contrato canónico no lleva `''` ni `undefined`).
 */
export function limpiarVacios(valor: unknown): unknown {
  if (valor === '') return undefined
  if (Array.isArray(valor)) return valor.map(limpiarVacios)
  if (valor && typeof valor === 'object' && Object.getPrototypeOf(valor) === Object.prototype) {
    const limpio: Record<string, unknown> = {}
    for (const [clave, v] of Object.entries(valor as Record<string, unknown>)) {
      const limpioV = limpiarVacios(v)
      if (limpioV !== undefined) limpio[clave] = limpioV
    }
    return limpio
  }
  return valor
}

/** Identificador canónico de una referencia SAP: su código (`doc_number`/`ref_id`/`sap_code`), no el id de UI. */
export function identificadorDeOrdenSap(orden: any): string {
  if (!orden || typeof orden !== 'object') return ''
  // `R-209` · C-02: sin código canónico se devuelve **ausencia** — el id de UI no viaja.
  const valor = orden.doc_number ?? orden.ref_id ?? orden.sap_code ?? ''
  return valor === '' || valor === null || valor === undefined ? '' : String(valor)
}

// ============================================================
// `R-190` · ubicación del evento — una sola fuente de verdad
// ============================================================

/** Tipos de `location_events` que derivan la ubicación del evento (`R-190` C-01; incubadora queda fuera, `R-194`). */
const EVENTOS_CON_UBICACION_DERIVADA = new Set([
  'bird_reception', 'bird_distribution', 'bird_transfer', 'bird_exit',
  'farm_inspection', 'transport_inspection', 'egg_collection', 'egg_dispatch',
  // `R-194`: la cadena de incubadora también es de `location_events` — su ubicación son
  // las declaradas por el lote incubadora (planta/galpón), nunca inventadas.
  'egg_reception_hatchery', 'chick_dispatch',
])

export interface FuentesDeUbicacion {
  eventType: string
  /** El lote seleccionado (o `null`): su galpón manda cuando existe (regla F-01e, C29). */
  lote?: { farm_id?: number | null; house_id?: number | null } | null
  /** Filas del formulario: destino de la fila 0 (distribución/inspección de granja) u origen/destino (traslado). */
  filas?: Array<{ source_house_id?: number | null; target_house_id?: number | null }>
  /** «Galpón del evento»: salida, recolección, despacho e inspección de transporte (C-05). */
  houseSeleccionado?: number | null
  /** Granja elegida a mano (inspección de granja, C-07). */
  granjaSeleccionada?: number | null
  /** Catálogo de galpones, para derivar la granja del galpón elegido cuando el lote no la declara (C-08). */
  galpones?: Array<{ id: number; farm_id?: number | null }>
}

/** `farm_id`/`house_id` del evento según la cadena de fuentes de `R-190` — sin inventar: sin fuente, ausencia. */
export function resolverUbicacionDelEvento({
  eventType, lote, filas, houseSeleccionado, granjaSeleccionada, galpones,
}: FuentesDeUbicacion): { farm_id?: number | null; house_id?: number | null } {
  if (!EVENTOS_CON_UBICACION_DERIVADA.has(eventType)) {
    // Fronteras (`R-194` incubadora, importación, etc.): conservan su mapeo actual.
    return { farm_id: lote?.farm_id ?? undefined, house_id: lote?.house_id ?? undefined }
  }
  let house: number | undefined = lote?.house_id ?? undefined
  let farm: number | undefined = lote?.farm_id ?? undefined
  if (farm === undefined && granjaSeleccionada != null) farm = granjaSeleccionada
  if (house === undefined) {
    if (eventType === 'bird_reception' || eventType === 'bird_distribution') {
      house = filas?.[0]?.target_house_id ?? undefined
    } else if (eventType === 'bird_transfer') {
      house = filas?.[0]?.source_house_id ?? filas?.[0]?.target_house_id ?? undefined
    } else if (eventType === 'farm_inspection') {
      house = filas?.[0]?.target_house_id ?? undefined
    } else {
      house = houseSeleccionado ?? undefined
    }
  }
  if (farm === undefined && house != null) {
    farm = galpones?.find((g) => g.id === house)?.farm_id ?? undefined
  }
  return { farm_id: farm ?? undefined, house_id: house ?? undefined }
}

// ============================================================
// `R-205` · etapa del asistente — derivada, no sólo por navegación
// ============================================================

const STAGES_VALIDOS = new Set([
  'grandparent_rearing', 'grandparent_production', 'breeder_rearing',
  'breeder_production', 'hatchery', 'broiler',
])

/** Etapa del asistente: `?stage=` manda; si no, el lote (`bird_type` + fase); sin contexto ⇒ `null` (paso 1). */
export function resolverStageDelAsistente({ search, lote, eventType }: {
  search?: string
  lote?: { bird_type?: string | null; fase?: string | null } | null
  eventType?: string | null
}): string | null {
  void eventType
  const pedida = new URLSearchParams(search || '').get('stage')
  if (pedida && STAGES_VALIDOS.has(pedida)) return pedida
  const tipo = lote?.bird_type
  if (!tipo) return null
  const fase = String(lote?.fase || '').toLowerCase()
  const enProduccion = fase.includes('prod') || fase.includes('producc')
  if (tipo === 'breeder') return enProduccion ? 'breeder_production' : 'breeder_rearing'
  if (tipo === 'grandparent') return enProduccion ? 'grandparent_production' : 'grandparent_rearing'
  if (tipo === 'broiler') return 'broiler'
  if (tipo === 'hatchery') return 'hatchery'
  return null
}
