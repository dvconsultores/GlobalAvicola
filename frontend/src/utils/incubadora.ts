/**
 * `GA-UAT-HATCHERY-S1` · `SPEC 021` A4/A6 — nombres que dependen de que el registro sea de incubadora.
 * Fuera de incubadora se conservan «Granja» y «Galpón».
 */
type Traductor = (clave: string, defecto?: any) => any

export const esDeIncubadora = (registro: any): boolean =>
  registro?.lot_bird_type === 'hatchery'
  || registro?.bird_type === 'hatchery'
  || registro?.event_type === 'hatchery_inspection'

export const etiquetaGranja = (t: Traductor, registro: any, clave: string): string =>
  esDeIncubadora(registro)
    ? t('common.farmOrHatchery', 'Granja / Incubadora')
    : t(clave, 'Granja')

export const etiquetaGalpon = (t: Traductor, registro: any, clave: string): string =>
  esDeIncubadora(registro)
    ? t('common.houseOrMachine', 'Galpón / Máquina')
    : t(clave, 'Galpón')

/** La clave guardada no cambia; solo lo que se lee. Un tipo desconocido se muestra tal cual. */
const CLASES_DE_HUEVO: Record<string, [string, string]> = {
  fertile: ['operations.fertile', 'Fértiles'],
  dirty: ['operations.dirty', 'Sucios'],
  broken: ['operations.broken', 'Rotos'],
  infertile: ['operations.infertile', 'Infértiles'],
  discarded: ['operations.discarded', 'Descartados'],
  contaminated: ['operations.contaminated', 'Contaminados'],
  dead_early: ['operations.deadEarly', 'Muertos tempranos'],
  dead_late: ['operations.deadLate', 'Muertos tardíos'],
  commercial: ['operations.commercial', 'Comerciales'],
}

export const etiquetaClaseDeHuevo = (t: Traductor, tipo: string): string => {
  const clase = CLASES_DE_HUEVO[tipo]
  return clase ? t(clase[0], clase[1]) : tipo
}
