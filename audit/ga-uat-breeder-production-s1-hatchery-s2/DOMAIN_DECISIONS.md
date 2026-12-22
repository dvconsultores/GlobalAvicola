# Decisiones de dominio pendientes — UAT Reproductoras-Producción S1 / Incubadora S2 (21-12-2026)

> Una observación de Yolinel Cortez es evidencia de comportamiento reportado: NO ratifica una regla nueva. Ninguna decisión de este documento está tomada ni implementada. Cada recomendación es del equipo técnico y requiere decisión del Propietario. Estado de todas: PENDIENTE_PROPIETARIO.

## DEC-02 — Corrección de cantidades de huevos (HAT-S2-03)
- Situación: las cantidades de huevos son inmutables (GA-REM-005); las correcciones solo existen para movimientos de aves y alimento.
- Pregunta: ¿se permite corregir cantidades de huevos y bajo qué gobierno?
- Recomendación: corrección gobernada mediante evento compensatorio (reversa + nuevo registro), motivo obligatorio, traza de auditoría, permiso específico y aprobación según umbral; nunca edición libre ni masiva.
- Alternativas: A) mantener inmutable y corregir solo con evento compensatorio manual por soporte; B) corrección gobernada (recomendada); C) edición libre (desaconsejada).
- Riesgos: desbalance del inventario y de la fosa PRE-CARGA si se edita sin compensación.
- Impacto técnico: probablemente sin migración; a confirmar en una SPEC propia con mutaciones. El Bloque F no se implementa hasta ratificar.

## DEC-04 — Máquina obligatoria en carga de incubación y transferencia a nacedora (HAT-S2-04, HAT-S2-06)
- Situación: hoy la máquina es opcional (validate_minimos_de_incubadora). Yolinel lo reitera en la Sesión 2. Estado previo: REQUIRES_CLIENT_PROCESS_CONFIRMATION.
- Recomendación: ratificar como obligatoria para eventos NUEVOS, con la máquina perteneciente a la planta elegida; los registros históricos y de cutover siguen legibles sin máquina (LEGACY_READABLE).
- Alternativas: A) opcional (actual); B) obligatoria siempre (recomendada); C) obligatoria solo si la planta tiene máquinas activas.
- Riesgos: bloquear plantas sin maestro de máquinas cargado; confirmar el proceso real del cliente.
- Impacto técnico: sin migración.

## DEC-06 — Destino del despacho de pollitos (HAT-S2-07)
- Situación: destination_farm_id es opcional en chick_dispatch (POST /lots/chick-batches ya exige destino).
- Recomendación: destino obligatorio (granja de destino o destino externo catalogado).
- Alternativas: A) opcional (actual); B) obligatorio solo granja; C) obligatorio granja o externo catalogado (recomendada).
- Riesgos: ventas a terceros sin granja propia.
- Impacto técnico: sin migración si el destino externo ya existe en maestros; si no, requiere catálogo.

## DEC-08 y DEC-13 — Ubicación del lote de incubadora y conflicto planta/granja (HAT-S2-01, HAT-S2-02)
- Situación: Lot no tiene planta; el formulario pide granja/galpón/área; la planta vive en hatchery_openings y hatchery_params; la visualización cae a la granja del lote (X-08, diseño A1). El backend no compara la planta del evento con la del lote.
- Recomendación (opción A de DEC-08): para lotes de tipo incubadora la planta cuenta como ubicación, granja/galpón no se piden, y el sistema rechaza un evento cuya planta contradiga la del lote.
- Alternativas: A) planta como ubicación (recomendada); B) mantener granja obligatoria; C) ambas opcionales.
- Riesgos: lotes mixtos y datos históricos; decidir si se agrega hatchery_id al lote (migración) o se deriva de la apertura (sin migración, más frágil).
- Impacto técnico: probable migración (SPEC propia).

## DEC-09 — Recolección de huevos vacía (RP-S1-01)
- Situación: la recolección se guarda con cantidades vacías o en cero (el frontend descarta filas con cantidad ≤ 0; el backend acepta egg_movements vacío). Una prueba existente fija este comportamiento.
- Recomendación: exigir al menos un tipo de huevo con cantidad > 0, o una marca explícita de «sin producción» (cero declarado, distinto de desconocido); sin ceros artificiales.
- Alternativas: A) permitir vacío (actual); B) exigir al menos una cantidad > 0 (recomendada); C) permitir cero declarado explícito.
- Riesgos: jornadas sin producción legítimas.
- Impacto técnico: sin migración.

## DEC-10 — Destino y transporte del despacho de huevos (RP-S1-02)
- Situación: destino y transporte son opcionales; no existe el concepto de tipo de destino.
- Recomendación: tipo de destino (Incubadora / Clasificación); si es Incubadora, planta destino y transporte obligatorios; si es Clasificación, no.
- Alternativas: A) todo opcional (actual); B) tipo de destino con reglas (recomendada); C) todo obligatorio.
- Riesgos: destinos externos no previstos.
- Impacto técnico: puede requerir un campo nuevo (migración); alternativa sin migración: extra_data.

## DEC-11 — Planta incubadora destino de los huevos (RP-S1-03)
- Situación: el selector «Incubadora destino» lista el maestro de máquinas y persiste hatchery_params[0].incubator_id; no existe columna de planta destino para huevos.
- Recomendación: campo estructurado destination_hatchery_id con selector del maestro de plantas acotado por empresa.
- Alternativas: A) extra_data (sin migración, sin integridad referencial); B) columna nueva (recomendada).
- Riesgos: histórico sin planta destino → LEGACY_READABLE.
- Impacto técnico: cambio de esquema (SPEC y migración propias). El selector actual se dejó intacto a propósito.

## DEC-12 — Contenido mínimo de la inspección de transporte (RP-S1-04, RP-S1-05A)
- Situación: la inspección se guarda como extra_data.transport_* libre, sin validador ni esquema; el bloque está duplicado entre salida de aves y despacho de huevos. SPEC 015 D3 mantiene el transporte opcional en salida de aves.
- Recomendación: el Propietario define el subconjunto mínimo obligatorio cuando hay transporte (propuesta de partida, NO ratificada: identificación del vehículo y resultado de la inspección); validar en backend y reutilizar un componente único.
- Alternativas: A) sin cambios; B) mínimo definido por el Propietario (recomendada); C) todos los campos obligatorios.
- Riesgos: inventar campos sin base de dominio.
- Impacto técnico: sin migración si se mantiene extra_data.

## Resumen
| Decisión | Hallazgos | Bloquea | Migración |
|---|---|---|---|
| DEC-02 | HAT-S2-03 | Bloque F | probablemente no |
| DEC-04 | HAT-S2-04, HAT-S2-06 | validación de máquina obligatoria | no |
| DEC-06 | HAT-S2-07 | destino de despacho de pollitos | no (si hay catálogo externo) |
| DEC-08/13 | HAT-S2-01, HAT-S2-02 | Bloque D | probable |
| DEC-09 | RP-S1-01 | Bloque B (recolección) | no |
| DEC-10 | RP-S1-02 | Bloque B (despacho) | posible |
| DEC-11 | RP-S1-03 | Bloque B (planta destino) | sí |
| DEC-12 | RP-S1-04, RP-S1-05A | Bloque C (inspección) | no |
