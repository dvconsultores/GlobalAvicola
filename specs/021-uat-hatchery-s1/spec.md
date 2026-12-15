# SPEC 021 · UAT Incubadora — Sesión 1 (08-12-2026)

Misión `GA-UAT-HATCHERY-S1-2026-12-08-INTEGRAL`. Fuente: informe de Yolinel Cortez (17 páginas) y mandato del Owner.
Línea base: `develop` `28fdf1f` (= contenido de `main` `f0459ea`). Estado: **IMPLEMENTADA** la parte confirmada · certificación local parcial (`audit/ga-uat-hatchery-s1-2026-12-08/`). Ninguna decisión nueva está RATIFIED.

## 1 · Clasificación inicial (análisis de código; la reproducción son los tests RED de cada bloque)

| ID | Tema | Clasificación | Prio | Causa raíz | Bloque |
|---|---|---|---|---|---|
| HAT-S1-01 | Lotes sin nombre de incubadora | CONFIRMED_PRODUCT_DEFECT | P2 | La planta de los lotes de carga inicial vive en `hatchery_openings`, que ningún listado lee | A |
| HAT-S1-02 | Etiquetas Granja/Galpón en lote y reportes | CONFIRMED_UI_DEFECT | P3 | Etiquetas fijas; el reporte no resuelve la apertura | A |
| HAT-S1-03 | Filtro por unidad del historial | CONFIRMED_PRODUCT_DEFECT | P2 | Filtra por tipo de evento, en cliente y después de paginar | E |
| HAT-S1-04 | Filtros al volver y combinados | CONFIRMED_UI_DEFECT | P2 | Revisión/aprobación guardan filtros solo en memoria; `explicit to` del botón volver | E |
| HAT-S1-05 | Inspección sin lote en Pendientes | EXPECTED_BEHAVIOR + DOMAIN_DECISION | P3 | `R-221`: nace con unidad `hatchery`; sin lote ≠ sin unidad | — |
| HAT-S1-06 | Incubadora ausente en historial | CONFIRMED_DATA_INTEGRITY_DEFECT | P1 | El formulario envía `farm_id` indefinido en clasificación, carga, ovoscopia, transferencia y nacimiento | A |
| HAT-S1-07 | Etiquetas en detalle de operación | CONFIRMED_UI_DEFECT | P3 | Etiquetas fijas; planta/máquina nunca se muestran | A |
| HAT-S1-08 | Error 500 al adjuntar PDF | CONFIGURATION_DEFECT | P2 | La imagen no crea `/app/media` para el usuario `avicola` (lectura de código; sin Docker local) | D |
| HAT-S1-09 | Revisión sin incubadora | CONFIRMED_PRODUCT_DEFECT | P2 | Igual que 06 | A |
| HAT-S1-10 | Revisión sin cantidades | CONFIRMED_UI_DEFECT | P2 | `ReviewDetail` no renderiza `hatchery_params`; encabezado de alimento fuera de condición | A |
| HAT-S1-11 | Corrección de cantidades | DOMAIN_DECISION (huevos/incubación); NOT_REPRODUCED (aves: ya se ofrece) | P1 | `GA-REM-005`: cantidades inmutables salvo aves/alimento (SPEC 015). Brechas de integridad en la corrección de aves ya habilitada | C |
| HAT-S1-12 | Clases de huevo en inglés | CONFIRMED_UI_DEFECT | P3 | Se imprime `egg_type` crudo | A |
| HAT-S1-13 | Inspección solo con fecha | CONFIRMED_API_DEFECT | P2 | La regla de contenido (`RR-28`) solo cubre `farm_inspection` | B |
| HAT-S1-14 | Recepción solo con lote | CONFIRMED_DATA_INTEGRITY_DEFECT (cantidad) + DOMAIN_DECISION (resto) | P1 | Sin regla de cantidad; se persiste `eggs_received=0` inventado | B |
| HAT-S1-15 | Clasificación vacía | CONFIRMED_API_DEFECT | P1 | Sin regla mínima | B |
| HAT-S1-16 | Carga sin máquina | DOMAIN_DECISION | P2 | Ningún contrato la exige (la cantidad sí se exige, BR-03) | B |
| HAT-S1-17 | Ovoscopia vacía | CONFIRMED_API_DEFECT (mínimo) + DOMAIN_DECISION (día, planta) | P2 | Sin regla mínima; además el día de ovoscopia se descarta en el formulario | B |
| HAT-S1-18 | Transferencia vacía | CONFIRMED_DATA_INTEGRITY_DEFECT (cantidad) + DOMAIN_DECISION (máquina, días) | P1 | Sin regla; la API acepta negativos | B |
| HAT-S1-19 | 200 nacidos vs 150 sanos+débiles | EXPECTED_BEHAVIOR + DOMAIN_DECISION | P3 | `BR-21`/`RR-15` permiten `≤`; la igualdad es `AOD-23` PENDING | — |
| HAT-S1-20 | Despacho sin granja destino | DOMAIN_DECISION | P1 | `OD-10.b` se aplica a `/lots/*-batches`, no al evento; el mandato prohíbe imponer destino granja si hay otros | — |
| HAT-S1-21 | Matriz transversal de incubadora | CONFIRMED_DATA_INTEGRITY_DEFECT | P1 | Tres fuentes de planta sin unificar (lote, apertura, parámetros) | A |

Hallazgos adicionales: **X-01** la corrección de aves omite validaciones (`chick_dispatch` fuera de `SALIDAS_DE_AVES`; bajar un nacimiento puede dejar saldo negativo; `BR-21` no se revalida) → C.
**X-02** el formulario no envía `idempotency_key` y reactiva Guardar antes de navegar (duplicados) → B.
**X-03** se ofrece adjuntar en estados que el backend rechaza y el archivo se escribe antes de validar el estado → D.
**X-05** la pantalla de revisión no lista los adjuntos ni enlaza al detalle de la operación (comportamiento anterior; el revisor los ve desde Historial). No se implementa: no fue reportado.
**X-04** los lotes de incubadora de carga inicial no pueden registrar recepción ni despacho desde la interfaz (`BR-08` exige granja y galpón) → decisión DEC-08.

## 2 · Criterios de aceptación

### A · Identidad y presentación (01, 02, 06, 07, 09, 10, 12, 21)
- A1 La planta visible se resuelve en lectura, sin migración y sin coincidencia por nombre. Eventos de incubadora: `hatchery_params.hatchery_id` (o la planta de su máquina) → `event.farm_id` → `lot.farm_id` → `hatchery_openings.hatchery_id`. Lotes: `farm_id` → apertura. Sin dato: vacío. Otros módulos no cambian.
- A1-bis (cierre 02) «Evento de incubadora» = lote de incubadora **o** operación de la etapa incubadora. Tener parámetros de incubadora no basta: `egg_dispatch` guarda ahí la incubadora destino y su origen sigue siendo la granja. Las operaciones de incubación no toman la granja ni la planta elegidas en otra operación; la clave de reintento acompaña al contenido.
- A2 Galpón/Máquina en eventos de incubadora: máquina declarada por el evento → nave registrada → máquina de la apertura. En lotes: nave → máquina de la apertura. Nunca inferida.
- A3 Los eventos nuevos de incubadora guardan la granja del lote. El filtro de granja incluye eventos sin `farm_id` cuyo lote es de esa granja.
- A4 Etiquetas «Granja / Incubadora» y «Galpón / Máquina» en lote, reporte, PDF, Excel y detalle de incubadora, y en las cabeceras de listas mixtas. Reproductoras, Progenitoras y Engorde conservan «Granja» y «Galpón» en sus detalles.
- A5 Detalle de operación y de revisión muestran cantidad cargada y transferida; no muestran «Movimientos de Alimento» sin alimento.
- A6 Clases de huevo en español (Venezuela) en detalle y revisión, incluidas las de ovoscopia; las claves guardadas no cambian.

### B · Validaciones (13–18, X-02), frontend y backend
- B1 `hatchery_inspection`: observación con texto, o temperatura/humedad/CO₂ declarados, o evidencia (patrón `RR-28`). Planta o máquina solas no cuentan.
- B2 `egg_reception_hatchery`: huevos fértiles recibidos > 0; no se persiste almacenamiento con cantidad inventada.
- B3 `egg_reception_classification` y `ovoscopy`: al menos una clase con cantidad > 0; ninguna negativa.
- B4 `transfer_to_hatcher`: cantidad transferida > 0. `incubation_load`: ninguna fila negativa (se conserva BR-03).
- B5 Si se declara máquina: activa y, si se declara planta, perteneciente a ella.
- B6 El día de ovoscopia escrito se guarda (día 0 permitido).
- B7 Un doble clic no crea dos eventos.
- Se preservan `fertile_eggs_to_pit` PRE-LOAD, BR-03 UNKNOWN fail-safe y O-15.

### C · Corrección de aves ya habilitada (11, X-01)
- C1 Corregir una cantidad nunca deja saldo de aves o pollitos viables negativo (salidas y entradas, incluido `chick_dispatch`).
- C2 `BR-21` se revalida al corregir un nacimiento.
- C3 No se habilitan campos nuevos; el evento original y `correction_logs` se preservan.

### D · Adjuntos (08, X-03)
- D1 La imagen crea `/app/media` propiedad de `avicola`.
- D2 Si el almacenamiento falla: 503 con mensaje en español, no 500; el estado se valida antes de escribir; nombres largos no fallan; el contenido del archivo debe corresponder al tipo declarado.
- D3 La interfaz ofrece adjuntar solo en los estados que el backend acepta. Formatos y tamaño sin cambios.

### E · Filtros (03, 04)
- E1 El filtro de etapa/unidad se aplica en el servidor antes de paginar, combinado con la granja, sin ampliar la autorización existente. Cría/levante vs producción según la fase del lote en la fecha del evento (sin fase = cría, como `resolveStageKey`).
- E2 Al volver del detalle se conservan los filtros en Historial, Revisión, Aprobaciones y Lotes (mecanismo `sessionStorage` de SPEC 004 FR-06).
- E3 Entrar desde el menú empieza sin filtros; cierre de sesión y cambio de empresa los borran.

## 3 · Decisiones pendientes del Owner (no implementadas)

| ID | Hallazgo | Regla vigente | Pregunta | Recomendación |
|---|---|---|---|---|
| DEC-01 | 05 | Inspección sin lote nace en unidad `hatchery` | ¿Debe además aparecer en Pendientes? | No: duplicaría la clasificación |
| DEC-02 | 11 | Cantidades de huevos/incubación inmutables; reversión bloqueada | ¿Se habilita corregirlas con revalidación de saldos? | Sí, en SPEC propia; mientras, anular y registrar de nuevo antes de aprobar |
| DEC-03 | 14 | Planta, granja de origen, orden: opcionales | ¿Cuáles son obligatorios? | Planta y granja de origen; la orden solo si siempre existe |
| DEC-04 | 16, 18 | Máquina y días opcionales | ¿Obligatorios máquina (carga y transferencia) y día? ¿Transferido ≤ cargado? | Máquina sí; ratificar el tope con el proceso real |
| DEC-05 | 19 | `sanos + débiles ≤ nacidos` | ¿Debe ser igual? (`AOD-23`) | Igualdad solo si no existe categoría intermedia |
| DEC-06 | 20 | Destino opcional en el evento | ¿Obligatorio? ¿Qué destinos externos existen? | Destino obligatorio: granja propia o destinatario externo declarado |
| DEC-07 | 17 | Día y planta opcionales | ¿Obligatorios en ovoscopia? | Sí el día; planta derivada del lote |
| DEC-08 | X-04 | `BR-08` exige granja y galpón en recepción y despacho | ¿La planta incubadora cuenta como ubicación para lotes de carga inicial? | Sí |

Mínimos implementados por el mandato (inspección con contenido, cantidad en recepción, clasificación, ovoscopia y transferencia): el Owner puede revocarlos en el retest.

## 4 · Fuera de alcance
Migraciones, sistema de capacidad de máquinas, `main`, producción, PR, `.github/workflows`.

## 5 · Cierre 02 (14-12-2026)

Revisión del delta, correcciones `1ed906e`, reproducción de X-04, permisos y diagnóstico de UAT: `audit/ga-uat-hatchery-s1-2026-12-08/CIERRE_02.md`. Resultado `BLOCKED` para UAT; X-04 sigue a la espera de `DEC-08`. X-07 (una corrección puede vaciar una inspección) queda señalado, sin reproducir.
