# MASTER FINDINGS - UAT Sesión 1 (Reproductora-Producción) y Sesión 2 (Incubadora)

## Resumen

- Total de hallazgos: 13

### Conteo por FINAL_STATUS

- FIXED_PENDING_RUNTIME: 2
- PENDING_OWNER_DECISION: 11

### Conteo por CLASSIFICATION

- NEW_FINDING: 6
- PREVIOUS_DECISION_STILL_PENDING: 7

---

## Hallazgos

### RP-S1-01

- ID: RP-S1-01
- DOCUMENT: SESION 1 - REPRODUCTORA-PRODUCCION 05-12-2026
- PAGE: 2
- SCREENSHOT_REFERENCE: PDF p.2 (capturas del propio PDF)
- BUSINESS_UNIT: Reproductora-Producción
- MODULE: Gestión Avícola
- OPERATION: Recolección de huevos
- ORIGINAL_TEST_STEPS: 1. Abrir Gestión Avícola > Recolección de huevos. 2. Registrar recolección con cantidades vacías o en cero. 3. Guardar.
- OBSERVED_RESULT: Se guarda la recolección con cantidades vacías o en cero (el front descarta filas con cantidad<=0 y el backend acepta egg_movements vacío -> 201)
- EXPECTED_RESULT: Rechazar o exigir al menos un tipo con cantidad según la regla de negocio
- SOURCE_OF_EXPECTATION: Propuesta de Yolinel (no regla ratificada)
- PREVIOUS_FINDING: ninguno
- PREVIOUS_DECISION: ninguna (nueva DEC-09)
- REPRODUCED: SI (inspección de código en eb8976d; no ejecutado en UAT: caído)
- ROOT_CAUSE: Ninguna SPEC exige cantidad; prueba uatS1.requiredRules.test.ts:103 fija el comportamiento actual
- CLASSIFICATION: NEW_FINDING
- SEVERITY: MEDIA
- DOMAIN_APPROVAL_REQUIRED: SI (DEC-09)
- IMPLEMENTATION: NO implementado
- TEST_EVIDENCE: n/a
- RUNTIME_EVIDENCE: NOT_PROVEN: UAT avicola.globaldv.net sin respuesta (TLS) y producción en 81ef5c7 no contiene los cambios
- FINAL_STATUS: PENDING_OWNER_DECISION

### RP-S1-02

- ID: RP-S1-02
- DOCUMENT: SESION 1 - REPRODUCTORA-PRODUCCION 05-12-2026
- PAGE: 2
- SCREENSHOT_REFERENCE: PDF p.2 (capturas del propio PDF)
- BUSINESS_UNIT: Reproductora-Producción
- MODULE: Despacho de huevos
- OPERATION: Despacho a Incubadora vs Clasificación
- ORIGINAL_TEST_STEPS: 1. Abrir Despacho de huevos. 2. Dejar destino y transporte vacíos. 3. Guardar.
- OBSERVED_RESULT: Se guarda con destino y transporte vacíos; no existe tipo de destino
- EXPECTED_RESULT: Si el destino es Incubadora, destino y transporte obligatorios; si es Clasificación no
- SOURCE_OF_EXPECTATION: Propuesta de Yolinel (no regla ratificada)
- PREVIOUS_FINDING: ninguno
- PREVIOUS_DECISION: DEC-06 (patrón de destino de despacho); nueva DEC-10
- REPRODUCED: SI (inspección de código en eb8976d; no ejecutado en UAT: caído)
- ROOT_CAUSE: destino/transporte opcionales; no hay concepto de tipo de destino externo
- CLASSIFICATION: PREVIOUS_DECISION_STILL_PENDING
- SEVERITY: MEDIA
- DOMAIN_APPROVAL_REQUIRED: SI (DEC-10)
- IMPLEMENTATION: NO implementado
- TEST_EVIDENCE: n/a
- RUNTIME_EVIDENCE: NOT_PROVEN: UAT avicola.globaldv.net sin respuesta (TLS) y producción en 81ef5c7 no contiene los cambios
- FINAL_STATUS: PENDING_OWNER_DECISION

### RP-S1-03

- ID: RP-S1-03
- DOCUMENT: SESION 1 - REPRODUCTORA-PRODUCCION 05-12-2026
- PAGE: 3
- SCREENSHOT_REFERENCE: PDF p.3 (capturas del propio PDF)
- BUSINESS_UNIT: Reproductora-Producción
- MODULE: Despacho de huevos
- OPERATION: Selector «Incubadora destino»
- ORIGINAL_TEST_STEPS: 1. Abrir Despacho de huevos. 2. Abrir el selector «Incubadora destino». 3. Revisar la lista de incubadoras mostrada.
- OBSERVED_RESULT: La lista mostrada es el maestro de máquinas (/masters/incubators), no el de plantas; persiste hatchery_params[0].incubator_id; no hay columna de planta destino para huevos
- EXPECTED_RESULT: Listar el maestro de Incubadoras (Plantas)
- SOURCE_OF_EXPECTATION: Propuesta de Yolinel (no regla ratificada)
- PREVIOUS_FINDING: ninguno
- PREVIOUS_DECISION: ninguna (nueva DEC-11)
- REPRODUCED: SI (inspección de código en eb8976d; no ejecutado en UAT: caído)
- ROOT_CAUSE: El selector usa el catálogo de máquinas; faltaría un campo/columna nuevo (esquema) para planta destino
- CLASSIFICATION: NEW_FINDING
- SEVERITY: ALTA
- DOMAIN_APPROVAL_REQUIRED: SI (DEC-11: requiere cambio de esquema)
- IMPLEMENTATION: NO implementado (el selector se dejó intacto a propósito)
- TEST_EVIDENCE: n/a
- RUNTIME_EVIDENCE: NOT_PROVEN: UAT avicola.globaldv.net sin respuesta (TLS) y producción en 81ef5c7 no contiene los cambios
- FINAL_STATUS: PENDING_OWNER_DECISION

### RP-S1-04

- ID: RP-S1-04
- DOCUMENT: SESION 1 - REPRODUCTORA-PRODUCCION 05-12-2026
- PAGE: 3
- SCREENSHOT_REFERENCE: PDF p.3 (capturas del propio PDF)
- BUSINESS_UNIT: Reproductora-Producción
- MODULE: Despacho de huevos
- OPERATION: Inspección de transporte
- ORIGINAL_TEST_STEPS: 1. Abrir Despacho de huevos. 2. Seleccionar transporte. 3. Guardar con la inspección de transporte vacía.
- OBSERVED_RESULT: Con transporte seleccionado se guarda con la inspección vacía
- EXPECTED_RESULT: Debe tener información registrada
- SOURCE_OF_EXPECTATION: Propuesta de Yolinel (no regla ratificada)
- PREVIOUS_FINDING: ninguno
- PREVIOUS_DECISION: ninguna (nueva DEC-12)
- REPRODUCED: SI (inspección de código en eb8976d; no ejecutado en UAT: caído)
- ROOT_CAUSE: extra_data.transport_* libre, sin validador ni esquema; JSX duplicado en bird_exit y egg_dispatch
- CLASSIFICATION: NEW_FINDING
- SEVERITY: MEDIA
- DOMAIN_APPROVAL_REQUIRED: SI (DEC-12)
- IMPLEMENTATION: NO implementado
- TEST_EVIDENCE: n/a
- RUNTIME_EVIDENCE: NOT_PROVEN: UAT avicola.globaldv.net sin respuesta (TLS) y producción en 81ef5c7 no contiene los cambios
- FINAL_STATUS: PENDING_OWNER_DECISION

### RP-S1-05A

- ID: RP-S1-05A
- DOCUMENT: SESION 1 - REPRODUCTORA-PRODUCCION 05-12-2026
- PAGE: 4
- SCREENSHOT_REFERENCE: PDF p.4 (capturas del propio PDF)
- BUSINESS_UNIT: Reproductora-Producción
- MODULE: Gestión Avícola
- OPERATION: Salida de aves: inspección de transporte
- ORIGINAL_TEST_STEPS: 1. Abrir Gestión Avícola > Salida de aves. 2. Seleccionar transporte. 3. Guardar con la inspección de transporte vacía.
- OBSERVED_RESULT: Igual que RP-S1-04 en Salida de Aves
- EXPECTED_RESULT: Debe tener información registrada
- SOURCE_OF_EXPECTATION: Propuesta de Yolinel (no regla ratificada)
- PREVIOUS_FINDING: ninguno
- PREVIOUS_DECISION: SPEC 015 D3 mantiene el transporte opcional en salida de aves; nueva DEC-12
- REPRODUCED: SI (inspección de código en eb8976d; no ejecutado en UAT: caído)
- ROOT_CAUSE: idem RP-S1-04
- CLASSIFICATION: NEW_FINDING
- SEVERITY: MEDIA
- DOMAIN_APPROVAL_REQUIRED: SI (DEC-12)
- IMPLEMENTATION: NO implementado
- TEST_EVIDENCE: n/a
- RUNTIME_EVIDENCE: NOT_PROVEN: UAT avicola.globaldv.net sin respuesta (TLS) y producción en 81ef5c7 no contiene los cambios
- FINAL_STATUS: PENDING_OWNER_DECISION

### RP-S1-05B

- ID: RP-S1-05B
- DOCUMENT: SESION 1 - REPRODUCTORA-PRODUCCION 05-12-2026
- PAGE: 5
- SCREENSHOT_REFERENCE: PDF p.5 (capturas del propio PDF)
- BUSINESS_UNIT: Reproductora-Producción
- MODULE: Gestión Avícola
- OPERATION: Salida de aves: peso promedio
- ORIGINAL_TEST_STEPS: 1. Abrir Gestión Avícola > Salida de aves. 2. Ingresar peso promedio negativo en machos y hembras. 3. Guardar.
- OBSERVED_RESULT: Se guardó un peso promedio negativo (machos y hembras)
- EXPECTED_RESULT: Solo valores >= 0
- SOURCE_OF_EXPECTATION: Regla técnica de no negatividad (0 se admite; None = desconocido, sin ceros artificiales)
- PREVIOUS_FINDING: ninguno
- PREVIOUS_DECISION: ninguna
- REPRODUCED: SI (inspección de código en eb8976d; no ejecutado en UAT: caído)
- ROOT_CAUSE: BirdMovementSchema/EggMovementSchema sin restricción; input sin min; NaN/Infinity daba 500
- CLASSIFICATION: NEW_FINDING
- SEVERITY: ALTA
- DOMAIN_APPROVAL_REQUIRED: NO (la no negatividad es regla técnica; 0 se admite y None=desconocido, sin ceros artificiales)
- IMPLEMENTATION: IMPLEMENTADO: backend 396c998 (Field ge=0, allow_inf_nan=False, manejador 422 de RequestValidationError); frontend 5ac2af3 (validador pesoInvalido, min=0, claves i18n)
- TEST_EVIDENCE: backend tests test_uat_breeder_hatchery_s2_weights.py (11) y _validation_handler.py (3); frontend uatBP.weightNonNegative.test.tsx (9); logs C1..C3
- RUNTIME_EVIDENCE: NOT_PROVEN en runtime: cambios en 396c998/5ac2af3 no desplegados; UAT avicola.globaldv.net sin respuesta (TLS) y producción en 81ef5c7 no contiene los cambios
- FINAL_STATUS: FIXED_PENDING_RUNTIME

### HAT-S2-01

- ID: HAT-S2-01
- DOCUMENT: SESION 2 - INCUBADORA 16-12-2026
- PAGE: 2-3
- SCREENSHOT_REFERENCE: PDF p.2-3 (capturas del propio PDF)
- BUSINESS_UNIT: Incubadora
- MODULE: Lotes
- OPERATION: Alta de lote de incubadora
- ORIGINAL_TEST_STEPS: 1. Abrir Incubadora > Lotes. 2. Dar de alta un lote tipo Incubadora. 3. Revisar los campos solicitados (granja/galpón/área).
- OBSERVED_RESULT: El formulario del lote pide granja/galpón/área aunque el lote es de una planta incubadora
- EXPECTED_RESULT: Para tipo Incubadora solicitar la Incubadora (planta)
- SOURCE_OF_EXPECTATION: Propuesta de Yolinel (no regla ratificada)
- PREVIOUS_FINDING: ninguno
- PREVIOUS_DECISION: DEC-08/X-04 (recomendada opción A); nueva DEC-13
- REPRODUCED: SI (inspección de código en eb8976d; no ejecutado en UAT: caído)
- ROOT_CAUSE: Lot no tiene planta; la planta solo vive en hatchery_openings/hatchery_params; el formulario siempre muestra granja
- CLASSIFICATION: PREVIOUS_DECISION_STILL_PENDING
- SEVERITY: ALTA
- DOMAIN_APPROVAL_REQUIRED: SI (DEC-08, DEC-13)
- IMPLEMENTATION: NO implementado
- TEST_EVIDENCE: n/a
- RUNTIME_EVIDENCE: NOT_PROVEN: UAT avicola.globaldv.net sin respuesta (TLS) y producción en 81ef5c7 no contiene los cambios
- FINAL_STATUS: PENDING_OWNER_DECISION

### HAT-S2-02

- ID: HAT-S2-02
- DOCUMENT: SESION 2 - INCUBADORA 16-12-2026
- PAGE: 3
- SCREENSHOT_REFERENCE: PDF p.3 (capturas del propio PDF)
- BUSINESS_UNIT: Incubadora
- MODULE: Recepción de huevos
- OPERATION: Dos registros para una misma planta
- ORIGINAL_TEST_STEPS: 1. Recibir huevos dos veces en una misma planta incubadora. 2. Revisar el origen mostrado en cada movimiento.
- OBSERVED_RESULT: El primer movimiento muestra la planta y el segundo la granja del lote
- EXPECTED_RESULT: Un solo origen coherente (planta)
- SOURCE_OF_EXPECTATION: Propuesta de Yolinel (no regla ratificada)
- PREVIOUS_FINDING: X-08 (fallback de visualización a la granja del lote, diseño A1)
- PREVIOUS_DECISION: DEC-08, DEC-13
- REPRODUCED: SI (inspección de código en eb8976d; no ejecutado en UAT: caído)
- ROOT_CAUSE: Precedencia de visualización por diseño; el backend no compara planta del evento vs planta del lote
- CLASSIFICATION: PREVIOUS_DECISION_STILL_PENDING
- SEVERITY: MEDIA
- DOMAIN_APPROVAL_REQUIRED: SI (DEC-08, DEC-13)
- IMPLEMENTATION: NO implementado
- TEST_EVIDENCE: n/a
- RUNTIME_EVIDENCE: NOT_PROVEN: UAT avicola.globaldv.net sin respuesta (TLS) y producción en 81ef5c7 no contiene los cambios
- FINAL_STATUS: PENDING_OWNER_DECISION

### HAT-S2-03

- ID: HAT-S2-03
- DOCUMENT: SESION 2 - INCUBADORA 16-12-2026
- PAGE: 2-3
- SCREENSHOT_REFERENCE: PDF p.2-3 (capturas del propio PDF)
- BUSINESS_UNIT: Incubadora
- MODULE: Correcciones
- OPERATION: Corregir cantidad de huevos
- ORIGINAL_TEST_STEPS: 1. Abrir Incubadora > Correcciones. 2. Intentar corregir la cantidad de huevos de un movimiento.
- OBSERVED_RESULT: No hay corrección de cantidades de huevos (solo aves/alimento por corrections/service.py SUBMOV_CORREGIBLES)
- EXPECTED_RESULT: Poder corregir con gobierno
- SOURCE_OF_EXPECTATION: Propuesta de Yolinel (no regla ratificada)
- PREVIOUS_FINDING: ninguno
- PREVIOUS_DECISION: DEC-02 (OWNER_DECISION_REQUIRED, GA-REM-005 cantidades inmutables)
- REPRODUCED: SI (inspección de código en eb8976d; no ejecutado en UAT: caído)
- ROOT_CAUSE: Política de inmutabilidad vigente; sin decisión del Propietario
- CLASSIFICATION: PREVIOUS_DECISION_STILL_PENDING
- SEVERITY: ALTA
- DOMAIN_APPROVAL_REQUIRED: SI (DEC-02)
- IMPLEMENTATION: NO implementado (Bloque F: prohibido antes de ratificar la política)
- TEST_EVIDENCE: n/a
- RUNTIME_EVIDENCE: NOT_PROVEN: UAT avicola.globaldv.net sin respuesta (TLS) y producción en 81ef5c7 no contiene los cambios
- FINAL_STATUS: PENDING_OWNER_DECISION

### HAT-S2-04

- ID: HAT-S2-04
- DOCUMENT: SESION 2 - INCUBADORA 16-12-2026
- PAGE: 4
- SCREENSHOT_REFERENCE: PDF p.4 (capturas del propio PDF)
- BUSINESS_UNIT: Incubadora
- MODULE: Carga de incubación
- OPERATION: Guardar sin máquina
- ORIGINAL_TEST_STEPS: 1. Abrir Incubadora > Carga de incubación. 2. Guardar sin seleccionar máquina de incubación.
- OBSERVED_RESULT: Se guarda la carga sin elegir máquina de incubación
- EXPECTED_RESULT: Máquina (incubadora) obligatoria
- SOURCE_OF_EXPECTATION: Propuesta de Yolinel (no regla ratificada)
- PREVIOUS_FINDING: ninguno
- PREVIOUS_DECISION: DEC-04 (REQUIRES_CLIENT_PROCESS_CONFIRMATION)
- REPRODUCED: SI (inspección de código en eb8976d; no ejecutado en UAT: caído)
- ROOT_CAUSE: validate_minimos_de_incubadora no exige máquina; opcional hasta confirmar proceso
- CLASSIFICATION: PREVIOUS_DECISION_STILL_PENDING
- SEVERITY: ALTA
- DOMAIN_APPROVAL_REQUIRED: SI (DEC-04; recomendación: ratificar dado que se reitera en S2)
- IMPLEMENTATION: NO implementado
- TEST_EVIDENCE: n/a
- RUNTIME_EVIDENCE: NOT_PROVEN: UAT avicola.globaldv.net sin respuesta (TLS) y producción en 81ef5c7 no contiene los cambios
- FINAL_STATUS: PENDING_OWNER_DECISION

### HAT-S2-05

- ID: HAT-S2-05
- DOCUMENT: SESION 2 - INCUBADORA 16-12-2026
- PAGE: 5
- SCREENSHOT_REFERENCE: PDF p.5 (capturas del propio PDF)
- BUSINESS_UNIT: Incubadora
- MODULE: Carga de incubación y transferencia
- OPERATION: Selector de máquina por planta
- ORIGINAL_TEST_STEPS: 1. Abrir Incubadora > Carga de incubación y transferencia. 2. Elegir una planta. 3. Revisar la lista de máquinas ofrecida.
- OBSERVED_RESULT: La lista de máquinas muestra todas las del maestro, sin filtrar por la planta elegida; además /masters/incubators|hatchers|houses devolvía máquinas de otras empresas
- EXPECTED_RESULT: Mostrar solo las máquinas de la planta elegida (aplica también a nacedoras)
- SOURCE_OF_EXPECTATION: Regla técnica de aislamiento entre empresas y coherencia (no requiere ratificación)
- PREVIOUS_FINDING: ninguno
- PREVIOUS_DECISION: ninguna
- REPRODUCED: SI (inspección de código en eb8976d; no ejecutado en UAT: caído)
- ROOT_CAUSE: MasterService._apply_company_filter solo filtraba con company_id (incubators/hatchers/houses no lo tienen); el formulario usaba listas completas
- CLASSIFICATION: NEW_FINDING
- SEVERITY: ALTA (fuga entre empresas)
- DOMAIN_APPROVAL_REQUIRED: NO (es aislamiento y coherencia técnica)
- IMPLEMENTATION: IMPLEMENTADO: backend 6c1ff5b (acotado por la empresa del padre; ruta GET /masters/hatcheries/{id}/hatchers); frontend 1c60d5c (filtro por planta, limpieza al cambiar de planta, etiqueta con planta si no hay selección)
- TEST_EVIDENCE: test_uat_breeder_hatchery_s2_masters_tenancy.py (7), _houses_tenancy.py (3), uatBP.hatcheryMachines.test.tsx (10)
- RUNTIME_EVIDENCE: NOT_PROVEN en runtime: cambios en 6c1ff5b/1c60d5c no desplegados; UAT avicola.globaldv.net sin respuesta (TLS) y producción en 81ef5c7 no contiene los cambios. Observación: la máquina sin hatchery_id declarado no se compara con la planta (validate_equipos_de_incubacion)
- FINAL_STATUS: FIXED_PENDING_RUNTIME

### HAT-S2-06

- ID: HAT-S2-06
- DOCUMENT: SESION 2 - INCUBADORA 16-12-2026
- PAGE: 6
- SCREENSHOT_REFERENCE: PDF p.6 (capturas del propio PDF)
- BUSINESS_UNIT: Incubadora
- MODULE: Transferencia a nacedora
- OPERATION: Guardar sin máquina nacedora
- ORIGINAL_TEST_STEPS: 1. Abrir Incubadora > Transferencia a nacedora. 2. Guardar sin seleccionar máquina nacedora.
- OBSERVED_RESULT: Se guarda la transferencia sin máquina nacedora
- EXPECTED_RESULT: Máquina nacedora obligatoria
- SOURCE_OF_EXPECTATION: Propuesta de Yolinel (no regla ratificada)
- PREVIOUS_FINDING: ninguno
- PREVIOUS_DECISION: DEC-04
- REPRODUCED: SI (inspección de código en eb8976d; no ejecutado en UAT: caído)
- ROOT_CAUSE: idem HAT-S2-04
- CLASSIFICATION: PREVIOUS_DECISION_STILL_PENDING
- SEVERITY: ALTA
- DOMAIN_APPROVAL_REQUIRED: SI (DEC-04)
- IMPLEMENTATION: NO implementado
- TEST_EVIDENCE: n/a
- RUNTIME_EVIDENCE: NOT_PROVEN: UAT avicola.globaldv.net sin respuesta (TLS) y producción en 81ef5c7 no contiene los cambios
- FINAL_STATUS: PENDING_OWNER_DECISION

### HAT-S2-07

- ID: HAT-S2-07
- DOCUMENT: SESION 2 - INCUBADORA 16-12-2026
- PAGE: 6-7
- SCREENSHOT_REFERENCE: PDF p.6-7 (capturas del propio PDF)
- BUSINESS_UNIT: Incubadora
- MODULE: Despacho de pollitos
- OPERATION: Destino del despacho
- ORIGINAL_TEST_STEPS: 1. Abrir Incubadora > Despacho de pollitos. 2. Guardar sin destino (destination_farm_id).
- OBSERVED_RESULT: destination_farm_id es opcional en chick_dispatch (POST /lots/chick-batches sí exige destino)
- EXPECTED_RESULT: Destino obligatorio
- SOURCE_OF_EXPECTATION: Propuesta de Yolinel (no regla ratificada)
- PREVIOUS_FINDING: ninguno
- PREVIOUS_DECISION: DEC-06
- REPRODUCED: SI (inspección de código en eb8976d; no ejecutado en UAT: caído)
- ROOT_CAUSE: destino opcional por diseño pendiente de decisión
- CLASSIFICATION: PREVIOUS_DECISION_STILL_PENDING
- SEVERITY: MEDIA
- DOMAIN_APPROVAL_REQUIRED: SI (DEC-06)
- IMPLEMENTATION: NO implementado
- TEST_EVIDENCE: n/a
- RUNTIME_EVIDENCE: NOT_PROVEN: UAT avicola.globaldv.net sin respuesta (TLS) y producción en 81ef5c7 no contiene los cambios
- FINAL_STATUS: PENDING_OWNER_DECISION

---

Los 12 escenarios solicitados son RP-S1-01..05 (con 05A/05B) y HAT-S2-01..07; 2 corregidos técnicamente (RP-S1-05B, HAT-S2-05), 11 filas pendientes de decisión del Propietario.

Observación de Yolinel = evidencia de comportamiento reportado, no ratificación de regla nueva.
