# Registro de decisiones pendientes — UAT Incubadora S1

Ninguna está RATIFIED ni implementada. Todas requieren aprobación de la propietaria (`OWNER_APPROVAL_REQUIRED = SÍ`).

## DEC-01 · HAT-S1-05 — Inspección sin lote y «Pendientes por clasificar»
- **Regla vigente:** `R-221`: la inspección de incubadora sin lote nace con unidad `hatchery`.
- **Comportamiento observado:** no aparece en «Pendientes por clasificar».
- **Pregunta:** ¿debe aparecer también allí?
- **Alternativas:** (a) no; (b) sí, hasta asignar lote.
- **Riesgo:** (b) duplica la clasificación por unidad; (a) puede dejar inspecciones sin lote para siempre.
- **Recomendación:** (a).

## DEC-02 · HAT-S1-11 — Corrección de cantidades de huevos e incubación
- **Regla vigente:** `GA-REM-005`: cantidades inmutables salvo aves y alimento (SPEC 015).
- **Comportamiento observado:** no se pueden corregir huevos cargados, clasificados ni transferidos.
- **Pregunta:** ¿se habilita, con revalidación de saldos y auditoría?
- **Alternativas:** (a) SPEC propia que lo habilite; (b) mantener y anular/registrar de nuevo.
- **Riesgo:** habilitarlo sin revalidar saldos en cadena rompe el inventario.
- **Recomendación:** (a); mientras tanto, anular y registrar de nuevo antes de aprobar.

## DEC-03 · HAT-S1-14 — Campos obligatorios de la recepción
- **Regla vigente:** solo la cantidad (desde SPEC 021).
- **Observado:** se admite sin planta, granja de origen ni orden.
- **Pregunta:** ¿cuáles son obligatorios?
- **Riesgo:** exigir la orden SAP cuando no siempre existe bloquea la operación.
- **Recomendación:** planta y granja de origen; orden solo si siempre existe.

## DEC-04 · HAT-S1-16 y 18 — Máquina y topes en carga y transferencia
- **Regla vigente:** máquina y días opcionales; la carga no puede superar lo disponible (BR-03); no hay tope de transferencia contra lo cargado.
- **Pregunta:** ¿máquina obligatoria? ¿día obligatorio? ¿transferido ≤ cargado?
- **Riesgo:** un tope mal definido impide registrar la realidad de planta.
- **Recomendación:** máquina obligatoria; confirmar el tope con el proceso real.

## DEC-05 · HAT-S1-19 — Nacidos frente a sanos + débiles
- **Regla vigente:** `sanos + débiles ≤ nacidos` (`BR-21`); la igualdad es `AOD-23`, pendiente.
- **Observado:** 200 nacidos con 150 sanos y débiles se acepta.
- **Pregunta:** ¿debe ser igual? ¿Existe una categoría intermedia (descarte, muertos en bandeja)?
- **Nota de dominio:** el formato de PROTINAL clasifica en primera y segunda calidad, cuenta y después sexa.
- **Recomendación:** exigir igualdad solo si no existe categoría intermedia.

## DEC-06 · HAT-S1-20 — Destino del despacho de pollitos
- **Regla vigente:** destino opcional en el evento; `OD-10.b` lo exige en los lotes de despacho.
- **Pregunta:** ¿obligatorio? ¿Qué destinos externos existen (venta, cliente)?
- **Riesgo:** exigir una granja propia impediría registrar despachos externos.
- **Recomendación:** obligatorio: granja propia o destinatario externo declarado.

## DEC-07 · HAT-S1-17 — Día y planta en ovoscopia
- **Regla vigente:** opcionales (el día ya se guarda).
- **Recomendación:** día obligatorio; planta derivada del lote.

## DEC-08 · X-04 — Lotes de incubadora sin granja ni galpón
- **Regla vigente:** `BR-08` exige granja y galpón en recepción de huevos y despacho de pollitos.
- **Observado:** los lotes de carga inicial de incubadora no los tienen.
- **Pregunta:** ¿la planta incubadora cuenta como ubicación?
- **Riesgo:** sin decisión, esos lotes no pueden operar desde la interfaz.
- **Recomendación:** sí. **Prioridad alta.**

## Mínimos aplicados por el mandato (la propietaria puede revocarlos en el retest)
Inspección con al menos un dato · recepción con huevos recibidos > 0 · clasificación y ovoscopia con al menos una clase · transferencia con cantidad > 0.
