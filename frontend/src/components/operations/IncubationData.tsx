/**
 * `SPEC 021` A5 (HAT-S1-10): las cantidades y días de incubación que el evento guarda.
 * No hay un valor «original» aparte: estos campos no son corregibles, así que son los efectivos.
 */
import { useTranslation } from 'react-i18next'

export const lineasDeIncubacion = (event: any, t: (k: string, d?: any) => any): string[] => {
  const lineas: string[] = []
  for (const hp of event?.hatchery_params || []) {
    if (hp?.quantity_loaded != null) lineas.push(`${t('operations.loaded', 'Cargados')}: ${hp.quantity_loaded}`)
    if (hp?.quantity_transferred != null) {
      lineas.push(`${t('operations.transferred', 'Transferidos')}: ${hp.quantity_transferred}`)
    }
  }
  const dia = (clave: string, etiqueta: string, defecto: string) => {
    const valor = event?.extra_data?.[clave]
    if (valor != null && valor !== '') lineas.push(`${t(etiqueta, defecto)}: ${valor}`)
  }
  dia('candling_day', 'operations.candlingDay', 'Día de ovoscopía')
  dia('incubation_day', 'operations.incubationDay', 'Día de incubación')
  return lineas
}

export default function IncubationData({ event }: { event: any }) {
  const { t } = useTranslation()
  const lineas = lineasDeIncubacion(event, t)
  if (lineas.length === 0) return null
  return (
    <div className="mt-4 pt-4 border-t border-slate-100" data-testid="incubation-data">
      <h3 className="font-semibold text-sm text-slate-600 mb-2">{t('operations.hatcheryParams', 'Incubadora')}</h3>
      {lineas.map((linea) => <div key={linea} className="text-xs text-slate-600">{linea}</div>)}
    </div>
  )
}
