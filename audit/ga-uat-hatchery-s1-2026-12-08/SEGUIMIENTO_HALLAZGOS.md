# Seguimiento de hallazgos — UAT Incubadora, Sesión 1 (08-12-2026)

Informe de origen: `SESION 1 - REVISION GESTION AVICOLA - INCUBADORA - 08-12-2026 - F.pdf` · SPEC 021.

- **IMPL** = commit de implementación indicado en `CERTIFICACION.md`.
- **SCREENSHOT**: capturas **locales** (arnés E2E) en `screenshots/`. No hay capturas de UAT: `avicola.globaldv.net` no responde.
- **E2E** = `e2e/proceso-spec021-uat-hatchery-s1.spec.ts`. Los pasos de retest están en `PAQUETE_RETEST.md`.
- La clasificación y el estado de la corrección son columnas distintas.

| ID | Pág. | Clasificación | STATUS | ROOT_CAUSE | DECISION | TEST | SCREENSHOT | RETEST |
|---|---|---|---|---|---|---|---|---|
| HAT-S1-01 | 1 | CONFIRMED_PRODUCT_DEFECT | FIXED | La planta de los lotes de carga inicial vive en `hatchery_openings`, que ningún listado leía | — | `test_uat_hatchery_s1_identity.py` | — | R1 |
| HAT-S1-02 | 2-3 | CONFIRMED_UI_DEFECT | FIXED | Etiquetas fijas; el reporte no resolvía la apertura | — | identity; `uatHS1.displays` | 06 | R2 |
| HAT-S1-03 | 4 | CONFIRMED_PRODUCT_DEFECT | FIXED | Filtro por tipo de evento, en el navegador y después de paginar | — | `..._history_filter.py`; `uatHS1.filters`; E2E | 07 | R3 |
| HAT-S1-04 | 4, 8 | CONFIRMED_UI_DEFECT | FIXED | Revisión y Aprobaciones guardaban filtros solo en memoria | — | `uatHS1.filters`; E2E | 07 | R4 |
| HAT-S1-05 | 5 | EXPECTED_BEHAVIOR | SIN CAMBIO · regla ratificada | `R-221`: la inspección sin lote nace con unidad `hatchery` | DEC-01 | — | — | R5 |
| HAT-S1-06 | 5 | CONFIRMED_DATA_INTEGRITY_DEFECT | FIXED | El formulario enviaba la granja vacía; la máquina elegida quedaba oculta tras el galpón del lote | — | identity; `uatHS1.hatcheryForm`; E2E | 04 | R6 |
| HAT-S1-07 | 6 | CONFIRMED_UI_DEFECT | FIXED | Etiquetas fijas; planta y máquina no se mostraban | — | identity; E2E | 04 | R6 |
| HAT-S1-08 | 7 | CONFIGURATION_DEFECT | FIXED · **no verificado en contenedor** | La imagen no creaba `/app/media` para el usuario de la aplicación (lectura de código: no hay Docker local) | — | `..._evidences.py`; E2E | 03 | R7 |
| HAT-S1-09 | 8 | CONFIRMED_PRODUCT_DEFECT | FIXED | Igual que 06 | — | identity; E2E | 05 | R8 |
| HAT-S1-10 | 9 | CONFIRMED_UI_DEFECT | FIXED | La revisión no pintaba los parámetros de incubación | — | `uatHS1.displays`; E2E | 05 | R8 |
| HAT-S1-11 | 10 | DOMAIN_DECISION_REQUIRED (huevos); NOT_REPRODUCED (aves) | PARCIAL: integridad de la corrección de aves corregida · edición de huevos pendiente | `GA-REM-005`: cantidades inmutables salvo aves y alimento. La corrección de aves omitía validaciones | DEC-02 | `..._corrections.py`; E2E | — | R9 |
| HAT-S1-12 | 10 | CONFIRMED_UI_DEFECT | FIXED | Se imprimía la clave interna del tipo de huevo | — | `uatHS1.displays`; E2E | — | R10 |
| HAT-S1-13 | 11 | CONFIRMED_API_DEFECT | FIXED | La regla de contenido solo cubría la inspección de granja | — | `..._validations.py`; E2E | 02 | R11 |
| HAT-S1-14 | 12 | CONFIRMED_DATA_INTEGRITY_DEFECT | FIXED (cantidad) · resto de campos pendiente | Sin regla de cantidad; se guardaba 0 inventado | DEC-03 | validations; E2E | 02 | R11 |
| HAT-S1-15 | 12 | CONFIRMED_API_DEFECT | FIXED | Sin regla mínima | — | validations; E2E | — | R11 |
| HAT-S1-16 | 13 | DOMAIN_DECISION_REQUIRED | SIN CAMBIO · decisión pendiente | Ningún contrato exige máquina (la cantidad sí, BR-03) | DEC-04 | — | — | R12 |
| HAT-S1-17 | 14 | CONFIRMED_API_DEFECT | FIXED (mínimo y día de ovoscopia) · obligatoriedad de día y planta pendiente | Sin regla mínima; el formulario descartaba el día | DEC-07 | validations; `uatHS1.hatcheryForm`; E2E | — | R11 |
| HAT-S1-18 | 14 | CONFIRMED_DATA_INTEGRITY_DEFECT | FIXED (cantidad) · máquina y tope pendientes | Sin regla; la API aceptaba negativos | DEC-04 | validations; E2E | — | R11 |
| HAT-S1-19 | 15 | EXPECTED_BEHAVIOR | SIN CAMBIO · decisión pendiente | `BR-21` permite sanos + débiles ≤ nacidos | DEC-05 | — | — | R13 |
| HAT-S1-20 | 16 | DOMAIN_DECISION_REQUIRED | SIN CAMBIO · decisión pendiente | `OD-10.b` rige los lotes de despacho, no este evento | DEC-06 | — | — | R14 |
| HAT-S1-21 | 16-17 | CONFIRMED_DATA_INTEGRITY_DEFECT | FIXED | Tres fuentes de planta sin unificar (lote, apertura, parámetros) | — | identity; E2E | 04, 05 | R1, R6, R8 |

## Totales

| Clasificación principal | N.º | ID |
|---|---|---|
| CONFIRMED_PRODUCT_DEFECT | 3 | 01, 03, 09 |
| CONFIRMED_UI_DEFECT | 5 | 02, 04, 07, 10, 12 |
| CONFIRMED_API_DEFECT | 3 | 13, 15, 17 |
| CONFIRMED_DATA_INTEGRITY_DEFECT | 4 | 06, 14, 18, 21 |
| CONFIGURATION_DEFECT | 1 | 08 |
| EXPECTED_BEHAVIOR | 2 | 05, 19 |
| DOMAIN_DECISION_REQUIRED | 3 | 11, 16, 20 |
| **TOTAL** | **21** | |

Remediación: **16** con su parte confirmada corregida (01-04, 06-10, 12-15, 17, 18, 21); **5** sin cambio funcional (05, 11, 16, 19, 20; en la 11 solo se corrigió la integridad de la corrección de aves).
Con decisión pendiente: 05, 11, 14, 16, 17, 18, 19, 20.

## Hallazgos adicionales (no reportados)

| ID | Descripción | STATUS |
|---|---|---|
| X-01 | La corrección de aves podía dejar saldos negativos y no revalidaba `BR-21` | FIXED |
| X-02 | El formulario no enviaba clave de idempotencia (duplicados por doble clic) | FIXED |
| X-03 | Se ofrecía adjuntar en estados rechazados y quedaban archivos huérfanos | FIXED |
| X-04 | Los lotes de incubadora de carga inicial no pueden registrar recepción ni despacho (`BR-08` exige granja y galpón) | ABIERTO · DEC-08 (confirmado por lectura de código, `validate_farm_house`; sin prueba) |
| X-05 | La pantalla de revisión no lista adjuntos ni enlaza al detalle de la operación (comportamiento anterior) | ABIERTO · propuesta de mejora |
| X-06 | El rol revisor de las semillas de prueba tiene `review:review` pero no `review:read`, que la pantalla exige | ABIERTO · revisar la configuración de roles reales |

## Cierre 02 (14-12-2026) — trazabilidad de los 16 corregidos

`1ed906e` corrige además tres defectos que introdujo la primera implementación (ver `CIERRE_02.md`). HAT-S1-05 pasa a comportamiento **ratificado** (`OD-10.c`, `R-221`).

| ID | FIX_EXISTS_IN_DEVELOP | FIX_HAS_AUTOMATED_TEST | FIX_IS_VISIBLE_IN_UAT | FIX_PRESERVES_PREVIOUS_CONTRACT |
|---|---|---|---|---|
| 01 | Sí | identity | No verificable | Sí |
| 02 | Sí | identity · displays | No verificable | Sí |
| 03 | Sí | history_filter · filters · E2E | No verificable | Sí |
| 04 | Sí | filters · E2E | No verificable | Sí |
| 06 | Sí | identity · hatcheryForm · E2E | No verificable | Sí, tras `1ed906e` |
| 07 | Sí | identity · E2E | No verificable | Sí |
| 08 | Sí | evidences · closure · E2E | No verificable | Sí |
| 09 | Sí | identity · E2E | No verificable | Sí |
| 10 | Sí | displays · E2E | No verificable | Sí |
| 12 | Sí | displays · E2E | No verificable | Sí |
| 13 | Sí | validations · E2E | No verificable | Sí |
| 14 | Sí | validations · E2E | No verificable | Sí |
| 15 | Sí | validations · E2E | No verificable | Sí |
| 17 | Sí | validations · hatcheryForm · E2E | No verificable | Sí |
| 18 | Sí | validations · E2E | No verificable | Sí |
| 21 | Sí | identity · E2E | No verificable | Sí, tras `1ed906e` |

«No verificable»: UAT no responde. Ninguno se clasifica como verificado en UAT.
