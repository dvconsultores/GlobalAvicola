# Plan de implementación por fases (preparado, NO ejecutado)

**Fecha:** 22-12-2026 · **Tarea:** GA-OWNER-DOMAIN-DECISIONS-SEC04-UAT-ENABLEMENT-05 · **Base:** `develop` `8e6070b`

> Ninguna fase se ejecuta sin la ratificación de las decisiones que la preceden. **Una migración por entidad:** no hay migración conjunta. Cada fase es una SPEC con su regresión, mutaciones y certificación, y se publica solo en `develop` (sin PR, sin tocar `main`, sin producción).
>
> **Excepción ya ejecutada:** la fase **D0 (contención SEC-04-01 C-1/C-2, más C-3 y el seguimiento en frontend) está COMPLETADA** el 22-12-2026 por autorización expresa de la propietaria y por lo recomendado que no exige el modelo definitivo: C-1/C-2 en `c5685c7` con pruebas y evidencia `af0a403`; seguimiento de frontend en `9215a09`; C-3 en `ab05da2`.
>
> **Excepción parcial, 22-12-2026:** dentro de **B1**, la propietaria ratificó por mensaje en la sesión (a través de la responsable técnica) **DEC-12** y la **parte común de DEC-09** (rechazar una recolección de huevos sin ninguna cantidad informada), y ambas quedaron **COMPLETAS** en `develop` en el commit `e2b15db`, sin migración. **DEC-04 (máquina obligatoria) sigue pendiente de ratificación y no se implementó**, y el estado `KNOWN_ZERO` («jornada sin producción») y la alternativa B («al menos una cantidad > 0») de DEC-09 siguen `PENDING`. Ninguna otra fase se ejecutó.

## Orden y dependencias

```
D0-contención C-1/C-2 + C-3 + frontend ── COMPLETADA el 22-12-2026 (c5685c7/af0a403, frontend 9215a09, C-3 ab05da2)
B1  DEC-12, DEC-09, DEC-04     ── sin migración, sin dependencias · PARCIAL: DEC-12 y parte común de DEC-09 COMPLETAS el 22-12-2026 (e2b15db); DEC-04 y KNOWN_ZERO pendientes
A1  DEC-08 + DEC-13            ── migración 1: lots.hatchery_id
A2  DEC-11 → DEC-10            ── migración 2: operational_events.destination_hatchery_id
B2  DEC-06 fase 1              ── depende de A1 (el despacho exige hoy granja de origen)
C   DEC-02 fase 1              ── depende de B1, A1 y A2 (cambian los validadores de saldo)
D   DEC-14 modelo ratificado   ── migración 3 solo si se ratifica el modelo C (híbrido)
```

## Orden y dependencias

```
D0-contención C-1/C-2 + C-3 + frontend ── COMPLETADA el 22-12-2026 (c5685c7/af0a403, frontend 9215a09, C-3 ab05da2)
B1  DEC-12, DEC-09, DEC-04     ── sin migración, sin dependencias · PARCIAL: DEC-12 y parte común de DEC-09 COMPLETAS el 22-12-2026 (e2b15db); DEC-04 y KNOWN_ZERO pendientes
A1  DEC-08 + DEC-13            ── migración 1: lots.hatchery_id
A2  DEC-11 → DEC-10            ── migración 2: operational_events.destination_hatchery_id
B2  DEC-06 fase 1              ── depende de A1 (el despacho exige hoy granja de origen)
C   DEC-02 fase 1              ── depende de B1, A1 y A2 (cambian los validadores de saldo)
D   DEC-14 modelo ratificado   ── migración 3 solo si se ratifica el modelo C (híbrido)
```

A1 y A2 son independientes entre sí y se publican por separado. Guardas del arnés a avanzar de forma consciente en cada migración: cabeza Alembic (hoy `i4d5e6f7a8b9`, fijada en `backend/tests/test_population_invariant.py:426` y `backend/tests/test_company_catalog.py:276`), recuento de rutas (hoy 244) y recuento de tablas (hoy 65).

## Fase A — identidad y ubicación

### A1 · DEC-08 + DEC-13 (planta del lote y conflicto lote/evento)
- **PRECONDITIONS:** DEC-08 y DEC-13 ratificadas; el cliente confirma si un lote puede cambiar de planta o repartirse; consulta a la base real de cuántos lotes de incubadora manuales usan granja que «representa» la planta.
- **OWNER_DECISIONS:** DEC-08, DEC-13.
- **FILES (principales, a confirmar en la SPEC):** `backend/app/masters/models.py` (`Lot`), `backend/app/lots/schemas.py` y `service.py`, `backend/app/operations/validators.py` (`validate_farm_house`, BR-08), `backend/app/operations/service.py`, `backend/app/cutover/service.py` (relleno desde la apertura), `frontend/src/pages/lots/LotFormPage.tsx`, `frontend/src/pages/operations/OperationFormPage.tsx`, `frontend/public/locales/*/translation.json`.
- **SCHEMA_IMPACT:** una columna opcional `lots.hatchery_id` con clave foránea a plantas e índice.
- **MIGRATIONS:** una, aditiva; relleno solo de los lotes de carga inicial desde su apertura; reversible mientras esté vacía.
- **HISTORICAL_COMPATIBILITY:** lotes sin planta siguen operando con granja y galpón; los lotes con eventos en dos plantas se marcan para revisión sin reescribirse; sin granjas ficticias.
- **TESTS:** pertenencia de la planta a la empresa; lote manual con y sin planta; carga inicial; evento que contradice la planta (rechazo con mensaje claro) y que no la indica (hereda); BR-08 no exige granja/galpón a un lote con planta; aislamiento entre empresas (A no asigna ni usa plantas de B); regresión de `HATCHERY_V4_PRELOAD`, `BR03_UNKNOWN_SAFETY`, `O15_UNKNOWN_AGGREGATION`, `O23_NULL_TO_MASTER`.
- **E2E:** recepción de huevos y despacho de pollitos sobre un lote de carga inicial sin granja (hoy responden «requiere una granja asignada»).
- **MUTATION:** quitar la comparación planta-evento/planta-lote; quitar la verificación de pertenencia; no heredar la planta; mantener BR-08 estricto. Todas deben morir.
- **RELEASE_GATES:** pruebas dirigidas verdes; regresión completa (~22 min, `nohup setsid`); guardas del arnés avanzadas; escaneo de secretos; commit de implementación → mutaciones con restauración por SHA explícito → regresión posterior → certificación; push a `develop`; `REMOTE_SHA_MATCH` PASS; paridad en UAT.

### A2 · DEC-11 → DEC-10 (planta destino y destino/transporte del despacho de huevos)
- **PRECONDITIONS:** DEC-11 y DEC-10 ratificadas; el cliente define qué es el «centro de clasificación» y si el huevo viaja en transporte hasta él; consulta a la base real de cuántos despachos guardan una máquina como destino.
- **OWNER_DECISIONS:** DEC-11, DEC-10.
- **FILES (principales):** `backend/app/operations/models.py` (`OperationalEvent`, `HatcheryParams`), `schemas.py`, `validators.py`, `service.py` (emparejamiento despacho/recepción por granja destino, que se conserva), `frontend/src/pages/operations/OperationFormPage.tsx`, `frontend/src/pages/operations/hatcheryMachines.ts`, locales.
- **SCHEMA_IMPACT:** una columna opcional `operational_events.destination_hatchery_id` con clave foránea a plantas.
- **MIGRATIONS:** una, aditiva, sin relleno masivo; reversión: se elimina la columna; si ya tiene datos el retroceso se detiene hasta decidir.
- **HISTORICAL_COMPATIBILITY:** los registros anteriores guardan el id de una máquina: la planta se deduce de la máquina al leer; **no se corrigen datos antiguos por coincidencia de nombres**; durante la transición el servidor acepta ambos formatos.
- **TESTS:** el selector lista plantas, no máquinas; tipo de destino; transporte obligatorio solo hacia planta incubadora; lectura de históricos; emparejamiento por granja intacto; aislamiento entre empresas.
- **E2E:** despacho de huevos hacia una planta con transporte; histórico legible.
- **MUTATION:** aceptar máquina como planta; transporte opcional hacia planta; destino de otra empresa. Todas deben morir.
- **RELEASE_GATES:** los de A1.

## Fase B — operaciones y validaciones

### B1 · DEC-12, DEC-09, DEC-04 (sin migración, sin dependencias) — PARCIALMENTE COMPLETADA (22-12-2026)
- **ESTADO:** `PARCIAL` · **COMPLETAS** el 22-12-2026 en `develop` **DEC-12** y la **parte común de DEC-09** (rechazar una recolección de huevos sin ninguna cantidad informada), ratificadas ese día por la propietaria a través de la responsable técnica, por mensaje en la sesión, tal como constaban en las fichas. `IMPLEMENTATION_SHA = e2b15dbbe4bd0124beec278ce23041712a6efe1f`, `NEW_MIGRATIONS = 0`. **PENDIENTE DE RATIFICACIÓN: DEC-04** (máquina obligatoria en carga y transferencia), no implementada; y **`PENDING`** el estado `KNOWN_ZERO` («jornada sin producción») y la alternativa B («al menos una cantidad > 0») de DEC-09. Ninguna otra decisión se tocó.
- **RESULTADO:** `PRODUCT_CODE_CHANGED = YES` en `backend/app/operations/validators.py` (`INSPECCION_DE_TRANSPORTE` con los seis parámetros y sus rangos —`density` 0–1000, `temperature` 0–50 °C, `duration_min` 0–2880 min—, el validador único `inspeccion_de_transporte_con_contenido`, `declara_inspeccion_de_transporte`, `validate_contenido_de_inspeccion` que exige ≥1 parámetro válido al evento `transport_inspection` y valida `bird_exit`/`egg_dispatch` solo si declaran alguna clave `transport_*` —`SPEC 015 D3`: el transporte sigue opcional—, con las observaciones y la evidencia sin sustituir a los parámetros; y `cantidad_informada_de_huevo` + `validate_cantidades_de_recoleccion`), en `backend/app/operations/service.py` (alta y edición, con la guarda que protege la edición de solo observaciones de eventos legados), y en el frontend (`transportInspection.ts` como espejo del validador, `TransportInspectionFields.tsx` como componente único usado en salida de aves, despacho de huevos y evento `transport_inspection`, `errorDeRecoleccionSinCantidad` en `operationPayload.ts`, compuertas en `OperationFormPage.tsx` y locales es/en). **Códigos de regla elegidos y registrados: `RR-35`** (inspección de transporte sin contenido) y **`RR-36`** (recolección sin ninguna cantidad informada). El cero explícito sigue aceptado: la regla es «ninguna cantidad informada», no «al menos una cantidad > 0».
- **PRUEBAS:** backend, archivo nuevo `backend/tests/test_b1_dec12_dec09_inspection_collection.py`, 47 casos (RED sobre el código antiguo: 27 fallidos / 20 pasan; GREEN 47 passed; evidencia `B1-backend-targeted.log`). Frontend, archivo nuevo `frontend/src/pages/operations/__tests__/b1.dec12.dec09.inspectionCollection.test.tsx`, 36 casos (31 + `DEC12-26..30`, añadidos para cerrar la mutación superviviente `F-M3`). Dos pruebas existentes se ajustaron sin debilitarlas: `r190.locationEventsHouse` (`AC-R190-08b`) añade el paso mínimo de un parámetro válido —enviar la inspección de transporte vacía ahora se rechaza— y `r220.loteB10` mueve sus guardas textuales al componente. Mutaciones: 15 aplicadas (10 backend, 5 frontend), 14 muertas de inmediato y 1 (`F-M3`, purga de claves vacías) sobrevivió → se añadieron `DEC12-26..30` → muerta (la matan las unitarias `DEC12-26`/`DEC12-27`; no es alcanzable por la UI porque los inputs numéricos entregan `NaN` y se omiten); evidencia `B1-mutaciones.log`. Regresión completa del backend: **2413 passed, 60 skipped, 0 failed** (45 min 28 s; antes 2366, más los 47 nuevos; `S10-regresion-completa-b1.log`). Frontend completo: 140 archivos, **903 passed + 1 skipped**, `tsc -b` rc=0 y `vite build` OK (`S11-frontend-completo-b1.log`).
- **LIMITACIÓN DECLARADA (por diseño).** El backend sigue aceptando desde la API un `bird_exit`/`egg_dispatch` como **no** inspección solo si no trae ninguna clave `transport_*`; si trae alguna clave presente sin valor válido, se rechaza con `RR-35`.
- **PENDIENTE DE CONFIRMACIÓN DEL CLIENTE (no bloquea lo implementado):** la lista de parámetros de inspección que deberían ser obligatorios (hoy ninguno lo es) y la unidad del campo reutilizado `transport_density` en el despacho de huevos (rótulo «Huevos por bandeja» con rango 0–1000, pensado para aves/m²).
- **E2E:** `NOT_RUN` (UAT inaccesible). Previsto: salida de aves y despacho de huevos con la misma inspección; carga y transferencia con máquina (esto último solo si DEC-04 se ratifica).
- **RELEASE_GATES:** los de A1; push a `develop` y verificación de paridad, pendientes.

#### Plan original de B1 (queda como referencia de lo previsto; la parte de máquina no se ejecutó)
- **PRECONDITIONS:** las tres ratificadas; el proceso productivo confirma si hay jornadas de recolección con producción cero y qué parámetros exige la inspección de transporte; confirmación de que todas las plantas tienen sus máquinas cargadas. *(Solo se ratificaron DEC-12 y la parte común de DEC-09; las dos confirmaciones de proceso siguen pendientes y no bloquearon lo implementado.)*
- **OWNER_DECISIONS:** DEC-12, DEC-09, DEC-04. *(Ratificadas el 22-12-2026: DEC-12 y la parte común de DEC-09. DEC-04 sigue pendiente.)*
- **FILES (principales):** `backend/app/operations/validators.py`, `schemas.py`, `service.py`; `frontend/src/pages/operations/OperationFormPage.tsx` y el formulario separado de «Inspección de transporte»; `frontend/src/pages/operations/hatcheryMachines.ts`; locales; datos de prueba que hoy crean cargas sin máquina. *(Lo ejecutado: `validators.py`, `service.py`, `OperationFormPage.tsx`, `transportInspection.ts`, `TransportInspectionFields.tsx`, `operationPayload.ts` y locales es/en; `schemas.py` y `hatcheryMachines.ts` no se tocaron.)*
- **SCHEMA_IMPACT:** ninguno. **MIGRATIONS:** ninguna.
- **HISTORICAL_COMPATIBILITY:** recolecciones vacías, cargas sin máquina e inspecciones antiguas siguen legibles; vigencia por fecha de entrada. *(Cumplido: la regla vive en las rutas de escritura, los históricos no se reescriben y la edición de solo observaciones de un evento legado no reevalúa `RR-35`.)*
- **TESTS:** un validador único de inspección (rangos; vacío no cuenta); tres estados de recolección (`UNKNOWN` rechazado, `KNOWN_ZERO` solo con marca explícita si se ratifica, positiva válida; incompleto no es cero); máquina por tipo y por planta del evento; legado sin exigir. *(Ejecutado lo de inspección y recolección `UNKNOWN`; `KNOWN_ZERO` y máquina quedan para cuando se ratifiquen.)*
- **E2E:** salida de aves y despacho de huevos con la misma inspección; carga y transferencia con máquina.
- **MUTATION:** aceptar formulario vacío; tratar `UNKNOWN` como cero; no validar la planta de la máquina; exigir máquina retroactivamente. *(Ejecutadas 15 sobre la parte implementada; las dos de máquina no aplican. Detalle en `B1-mutaciones.log`.)*
- **RELEASE_GATES:** los de A1.

### B2 · DEC-06 fase 1 (destino del despacho de pollitos)
- **PRECONDITIONS:** DEC-06 ratificada; **A1 publicada**; el cliente confirma si hay ventas a terceros (si las hay, la fase 2 —catálogo de externos— se especifica aparte con su propia migración).
- **OWNER_DECISIONS:** DEC-06.
- **FILES:** `backend/app/operations/validators.py`, `schemas.py`, `service.py` (trazabilidad hacia la granja de engorde), formulario de despacho, locales.
- **SCHEMA_IMPACT / MIGRATIONS:** ninguno en fase 1.
- **HISTORICAL_COMPATIBILITY:** despachos anteriores sin destino legibles.
- **TESTS:** destino obligatorio como granja propia de la empresa; destino ajeno rechazado; trazabilidad generada.
- **E2E:** despacho de pollitos con destino.
- **MUTATION:** destino opcional; granja de otra empresa aceptada.
- **RELEASE_GATES:** los de A1.

## Fase C — correcciones gobernadas

### C · DEC-02 fase 1 (corrección de cantidades de huevos)
- **PRECONDITIONS:** DEC-02 ratificada **incluyendo el levantamiento expreso de `GA-REM-005` y `OD-19 §18` para este alcance**; umbral de aprobación y correcciones reales confirmados por el cliente; fases A1, A2 y B1 publicadas; decisión sobre las copias de cantidad en los lotes de trazabilidad de huevos (actualizar o marcar).
- **OWNER_DECISIONS:** DEC-02.
- **FILES (principales):** `backend/app/corrections/service.py` y `router.py`, `backend/app/operations/validators.py` (saldos de huevos), cálculo de saldos de huevos, frontend de correcciones, locales.
- **SCHEMA_IMPACT / MIGRATIONS:** ninguno en fase 1 (`correction_logs` es genérico). La fase 2 (reverso con compensación) es una SPEC aparte.
- **HISTORICAL_COMPATIBILITY:** eventos originales intactos; correcciones registradas aparte con valor original.
- **TESTS:** original inmutable; valor anterior y nuevo; motivo y tipo obligatorios; permiso propio; revisión por otro usuario; inventario recalculado; saldo imposible rechazado; operación posterior dependiente rechazada o marcada; auditoría; aislamiento entre empresas; `OD-19` sigue bloqueando lo no cubierto.
- **E2E:** corregir una recolección no aprobada y verificar saldos.
- **MUTATION:** permitir saldo negativo; omitir el motivo; omitir la revisión; reescribir el original.
- **RELEASE_GATES:** los de A1.

## Fase D — seguridad de catálogos (DEC-14)

### D0 · Contención — COMPLETADA (22-12-2026)
- **ESTADO:** `COMPLETADA` · C-1 y C-2 autorizadas por la propietaria y aplicadas en `develop`; **C-3 y el seguimiento de frontend, completados** el 22-12-2026 con lo recomendado que no requiere ratificación de dominio. `IMPLEMENTATION_SHA = c5685c793947c4f12d3fad4ef1e4eb62a49cc897`, `TEST_EVIDENCE_SHA = af0a403210d15953a243cce75bec80ee8bec8423`, `FRONTEND_SHA = 9215a09d95bfbf44b9d3b9ef695030451302faec`, `C3_SHA = ab05da2d191a178dc54121e5793432280344479a`. DEC-14 (modelo definitivo A/B/C) sigue pendiente de ratificación y abre D1.
- **RESULTADO:** `PRODUCT_CODE_CHANGED = YES` en `backend/app/masters/service.py` (`_CATALOGOS_SOLO_AUTORIDAD_GLOBAL` `{breeds, productive_phases}`, `_exigir_autoridad_global()` con `403` antes de resolver la fila, `_verificar_linea_genetica` vía `verificar_catalogo_de_empresa`), en `backend/app/lots/service.py` (C-3: la raza del lote debe existir y estar vigente al crear y al cambiarla, `400 BR-07` «Raza no encontrado»/«Raza inactiva», semántica `OD-21` en la edición) y en el frontend (`frontend/src/pages/masters/MasterListPage.tsx` y `frontend/public/locales/{es,en}/translation.json`: `breeds` y `productive-phases` de solo lectura para quien no es SuperAdmin, con aviso i18n); `NEW_MIGRATIONS = 0`; la lectura no cambia (ambas empresas siguen viendo razas y fases). La autoridad global sin empresa solo admite líneas de plataforma y un `PUT`/`DELETE` le da `404` por el filtro de inquilino *fail-closed* preexistente (OD-14.d); ampliar `_CONTROL_GLOBAL` toca una superficie certificada de OD-14 y queda como decisión.
- **PRUEBAS:** C-1/C-2: 23 casos en verde sin `xfail`, matriz de 86 casos, 8/8 mutantes KILLED y 14 archivos de aislamiento en verde; regresión completa del backend en verde (`S8-regresion-completa-c1c2.log`: 2358 passed, 60 skipped). Frontend: 4 casos nuevos (RED 2 → GREEN 4), 139 archivos / 868 pruebas en verde, `tsc -b` y `vite build` limpios (`F1-frontend-global-readonly.log`). C-3: 8 casos nuevos (RED 4 → GREEN 8), 50 archivos de lotes y aislamiento en verde, mutación M1..M6 6/6 KILLED (`C3-targeted.log`, `C3-mutaciones.log`); regresión completa del backend tras C-3 **PASS** (`S9-regresion-completa-c3.log`: arnés completo, 2366 passed, 60 skipped, 0 failed, 0 errores, 35 min 51 s, sobre `ab05da2` con producto idéntico; = las 2358 previas + las 8 de C-3).
- **PENDIENTE DE D0:** la ratificación de DEC-14 (modelo definitivo A/B/C), que abre D1, y la limitación OD-14.d.

#### Plan original de D0 (queda como referencia de lo previsto; `router.py` no se tocó y el frontend se tocó después, en `9215a09`, para el seguimiento de solo lectura)
- **PRECONDITIONS:** autorización expresa de C-1 y/o C-2 (`DEC14_RAZAS_Y_CATALOGOS_GLOBALES.md` §6); consulta de impacto a la base real (qué roles de empresa tienen `masters` de escritura y qué razas crearon).
- **OWNER_DECISIONS:** autorización de la contención (no exige el modelo definitivo).
- **FILES:** `backend/app/masters/router.py`, `backend/app/masters/service.py`, retirar los `xfail` de `backend/tests/test_sec04_01_shared_catalogs_05.py`; frontend: ocultar acciones de edición en razas y fases para roles de empresa.
- **SCHEMA_IMPACT / MIGRATIONS:** ninguno.
- **HISTORICAL_COMPATIBILITY:** las razas y fases existentes no cambian.
- **TESTS:** los 12 casos de `test_sec04_01_shared_catalogs_05.py` en verde sin `xfail`; matriz de 86 casos; los nueve archivos de aislamiento; autoridad global sí puede escribir. *(Previsión original; lo ejecutado fue más amplio: 23 casos en verde sin `xfail`, 86 casos de matriz, 8/8 mutantes KILLED y 14 archivos de aislamiento y maestros en verde — ver `TASK_CLOSURE_REPORT.md`.)*
- **E2E:** pantalla de maestros con un rol de empresa (sin edición de razas) y con autoridad global.
- **MUTATION:** quitar el guardián de escritura; quitar la verificación de línea genética. Deben morir al menos cinco casos.
- **RELEASE_GATES:** los de A1 (regresión focalizada bastaría si solo cambia `masters`; la decide la SPEC).

### D1 · Modelo ratificado
- **PRECONDITIONS:** DEC-14 ratificada (A, B o C).
- **SCHEMA_IMPACT / MIGRATIONS:** A: ninguno. C: una columna opcional de empresa en razas (migración aditiva propia, sin relleno obligatorio: lo existente queda como de plataforma). B: desaconsejada.
- **TESTS / MUTATION / RELEASE_GATES:** como D0 más aislamiento de lectura y escritura por empresa del nuevo modelo; permiso especializado de plataforma si se ratifica.

## Reglas comunes a todas las fases

Rama `develop` únicamente; staging explícito; sin PR, sin `create-pr.sh` (fusiona sola a `main`), sin tocar `main` ni producción; proteger la evidencia histórica de `audit/` antes de un E2E completo (`git restore` de lo que reescriba); mutaciones solo después del commit de implementación; restauración por `git restore --source=<IMPLEMENTATION_SHA> -- <archivo>`.
