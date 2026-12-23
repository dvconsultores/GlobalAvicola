/**
 * R-220 · B10 (F §3, G-27) — RED: cosméticos R7–R12/R14/R15.
 *
 * ítems de PRESENTACIÓN/CSS (wraps, inputMode, chevron): no hay comportamiento
 * runtime observable en jsdom, así que la guarda es textual sobre la fuente del
 * componente — es una verificación de artefacto, documentada como tal.
 */
import { describe, it, expect } from 'vitest'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { dirname, resolve } from 'node:path'

// Nota: en jsdom el `URL` global resuelve contra `http://localhost:3000` — se usa
// resolución de node para leer las fuentes.
const here = dirname(fileURLToPath(import.meta.url))
const src = (rel: string) => readFileSync(resolve(here, '..', rel), 'utf8')

describe('R-220 · B10 · cosméticos R7–R12/R14/R15', () => {
  it('R7 · ReviewDetail: los renglones observación+botón envuelven en <420px', () => {
    const s = src('pages/review/ReviewDetail.tsx')
    // Dos contenedores (revisión y devolución) deben poder envolver.
    expect((s.match(/flex flex-wrap gap-2 items-center/g) ?? []).length).toBe(2)
  })

  it('R8 · Toast: contenedor limitado al viewport en móvil (no sobresale a 390px)', () => {
    const s = src('components/Toast.tsx')
    expect(s).toContain('max-w-[calc(100vw-2rem)]')
    expect(s).not.toContain('gap-2 max-w-sm')
  })

  it('R9 · OperationFormPage: etiqueta de parámetros a ancho completo en móvil', () => {
    const s = src('pages/operations/OperationFormPage.tsx')
    // `DEC-12` (ratificada el 22-12-2026): las únicas filas con etiqueta y campo en línea eran
    // las de la inspección de transporte, que ahora viven en el componente único que comparten
    // la salida de aves, el despacho de huevos y el evento. El invariante se comprueba donde
    // está el markup; la etiqueta sigue a ancho completo en móvil.
    const inspeccion = src('pages/operations/TransportInspectionFields.tsx')
    expect(inspeccion).toContain('flex flex-wrap items-center gap-3')
    expect(inspeccion).toContain('w-full sm:w-44 shrink-0')
    expect(s).not.toContain('<input type="hidden" {...register(`inspection_details.')
  })

  it('R10 · Dashboard: KPIs apilan en <420px (sin corte de etiquetas)', () => {
    const s = src('pages/dashboard/DashboardPage.tsx')
    expect(s).toContain('max-[419px]:grid-cols-1')
    expect(s).not.toContain('grid grid-cols-3 gap-2.5"')
  })

  it('R11 · LotDetail: cabecera con wrap (el título no se comprime)', () => {
    const s = src('pages/lots/LotDetailPage.tsx')
    expect(s).toContain('flex flex-wrap items-center gap-3 mb-6')
  })

  it('R12 · ApprovalPanel: barra de lote con wrap', () => {
    const s = src('pages/approvals/ApprovalPanel.tsx')
    expect(s).toContain('flex flex-wrap items-center justify-between gap-2 shadow-sm')
  })

  it('R14 · todos los input number declaran inputMode decimal (61 tras la semana derivada)', () => {
    const s = src('pages/operations/OperationFormPage.tsx')
    // `DEC-12` (ratificada el 22-12-2026): los `<input type="number">` de la inspección de
    // transporte se mudaron al componente único que comparten la salida de aves, el despacho de
    // huevos y el evento; el recuento de literales repartidos entre los dos archivos baja de 61
    // a 56 porque el bloque estaba triplicado. La regla que este guarda protege sigue intacta:
    // ningún input number sin `inputMode="decimal"`.
    const inspeccion = src('pages/operations/TransportInspectionFields.tsx')
    const fuente = `${s}\n${inspeccion}`
    const nums = (fuente.match(/type="number"/g) ?? []).length
    const modes = (fuente.match(/type="number" inputMode="decimal"/g) ?? []).length
    // `SPEC 020 §6` · `RR-30`/`RR-34`: la «Semana» de mortalidad, descarte, pesaje y alimento dejó
    // de ser un input — se muestra derivada de solo lectura (`SemanaDerivada`) — así que el total
    // bajó de 65 a 61 y, con la inspección de transporte deduplicada, a 56.
    expect(nums).toBe(56)
    expect(modes).toBe(nums)
  })

  it('R15 · selects <1024px con chevron propio (no "parecen inputs")', () => {
    const s = src('index.css')
    expect(s).not.toContain('background-image: none !important;')
    expect(s).toContain('data:image/svg+xml')
  })
})
