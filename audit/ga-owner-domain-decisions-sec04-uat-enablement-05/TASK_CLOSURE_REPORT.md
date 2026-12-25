# TASK CLOSURE REPORT — GA-OWNER-DOMAIN-DECISIONS-SEC04-UAT-ENABLEMENT-05

**Fecha:** 22-12-2026 · **Proyecto:** Global Avícola · **Resultado:** documentación y seguridad de pruebas completas; **la contención SEC-04-01 C-1/C-2 fue autorizada por la propietaria y quedó aplicada en `develop`**; el 22-12-2026 se aplicaron además, a petición de la propietaria, lo recomendado que no requiere ratificación de dominio: el **seguimiento de frontend** (`9215a09`) y la **contención menor C-3** (`ab05da2`); y ese mismo día la propietaria **ratificó DEC-12 y la parte común de DEC-09**, que quedaron **implementadas en `develop`** (`e2b15db`, fase B1, sin migración); el **23-12-2026 ratificó DEC-04** («ratifico», por mensaje en la sesión), **implementada en `develop`** en `d2c4a3c` (`RR-37`, sin migración), con lo que la fase B1 queda **COMPLETADA salvo el `KNOWN_ZERO` de DEC-09**. Ese mismo 23-12-2026 la propietaria **ratificó DEC-08 y DEC-13 como solución conjunta** («si ratifico», por mensaje en la sesión), **implementadas en `develop` en `1aa2236`** con la **primera migración del plan** (`j5e6f7a8b9c0`, columna opcional `lots.hatchery_id`, cabeza Alembic nueva) y los códigos `RR-38`/`RR-39`, con lo que la **fase A1 queda COMPLETADA**. El **25-12-2026** la responsable técnica **ratificó DEC-11 y DEC-10** por instrucción en la sesión («no me sigas preguntando… claro que ratificas…» = la opción recomendada de la ficha), **implementadas en `develop` en `ad92aca`** con la **segunda migración del plan** (`k6f7a8b9c0d1`, columna opcional `operational_events.destination_hatchery_id`, cabeza Alembic nueva sobre `j5e6f7a8b9c0`) y los códigos `RR-40`/`RR-41`, con lo que la **fase A2 queda COMPLETADA**; por la misma instrucción de la responsable técnica de ese día ratificó **DEC-06 fase 1** (la opción recomendada de la ficha), **implementada en `develop` en `eda0d01`** **sin migración** con el código nuevo `RR-42` («Indique la granja destino del despacho de pollitos»), con lo que la **fase B2 queda COMPLETADA en su fase 1**; y por la misma instrucción de la responsable técnica de ese día ratificó **DEC-02 fase 1** (la opción recomendada de la ficha), con el **levantamiento expreso de `GA-REM-005` / `OD-19 §18` SOLO para la cantidad de las filas de la recolección de huevos no aprobada**, **implementada en `develop` en `7158d26`** **sin migración** con el código nuevo `RR-43` («La corrección de la cantidad de huevos solo se admite en la recolección de huevos») y `BR-02` para el saldo de huevos imposible, con lo que la **fase C queda COMPLETADA en su fase 1**. El resto de las decisiones de dominio (DEC-14, la **fase 2 de DEC-02** —reverso/compensación de eventos aprobados, cadena despacho→recepción→carga y copias de cantidad de los lotes de trazabilidad `EggBatch`—, la **fase 2 de DEC-06** —destinatario externo, pendiente de que el cliente confirme ventas a terceros—, la parte `KNOWN_ZERO`/alternativa B de DEC-09 y el tope de transferencia) y la recuperación de UAT quedan pendientes de personas externas a esta sesión.

## Repository

```text
REPOSITORY = GlobalAvicola (dvconsultores/GlobalAvicola)
BRANCH = develop
BASELINE_SHA = 8e6070be0d9e65d92e2f72930617bb255fbb82f4
TEST_COMMIT = 543d833  (pruebas de seguridad, sin código de producto)
IMPLEMENTATION_COMMIT_C1C2 = c5685c793947c4f12d3fad4ef1e4eb62a49cc897  (contención SEC-04-01 C-1/C-2 en backend/app/masters/service.py)
TEST_EVIDENCE_COMMIT_C1C2 = af0a403210d15953a243cce75bec80ee8bec8423  (pruebas y evidencia de la contención)
IMPLEMENTATION_COMMIT_FRONTEND = 9215a09d95bfbf44b9d3b9ef695030451302faec  (seguimiento en frontend: razas y fases de solo lectura para quien no es SuperAdmin; MasterListPage y locales es/en)
IMPLEMENTATION_COMMIT_C3 = ab05da2d191a178dc54121e5793432280344479a  (contención SEC-04-01 C-3 en backend/app/lots/service.py)
IMPLEMENTATION_COMMIT_B1 = e2b15dbbe4bd0124beec278ce23041712a6efe1f  (fase B1: DEC-12 y parte común de DEC-09; backend/app/operations/validators.py, service.py y frontend de operaciones; sin migración)
IMPLEMENTATION_COMMIT_B1_DEC04 = d2c4a3c  (fase B1, DEC-04 ratificada el 23-12-2026: máquina obligatoria en carga y transferencia, RR-37; backend/app/operations/{validators.py,service.py} y frontend/src/pages/operations/{operationPayload.ts,OperationFormPage.tsx} más locales es/en; sin migración)
IMPLEMENTATION_COMMIT_A1 = 1aa22368a4f75dc8e2d36bd000c411ce43045941  (fase A1, DEC-08 y DEC-13 ratificadas el 23-12-2026: la planta incubadora como ubicación operativa del lote de incubadora, RR-38 y RR-39; backend/app/masters/models.py, backend/alembic/versions/j5e6f7a8b9c0_dec08_dec13_lot_hatchery_plant.py, backend/app/lots/{schemas,service,router}.py, backend/app/operations/{service,validators}.py, backend/app/cutover/service.py y frontend de lotes y operaciones más locales es/en; CON migración)
IMPLEMENTATION_COMMIT_A2 = ad92aca  (fase A2, DEC-11 y DEC-10 ratificadas el 25-12-2026: el despacho de huevos declara su destino (planta incubadora o granja) y el transporte es obligatorio hacia una planta incubadora, RR-40 y RR-41; backend/app/operations/{models.py,schemas.py,validators.py,service.py,enrichment.py}, backend/alembic/versions/k6f7a8b9c0d1_dec11_dec10_event_destination_hatchery.py y frontend/src/pages/operations/{OperationFormPage.tsx,OperationDetailPage.tsx,operationPayload.ts}, frontend/src/types/domain.types.ts y locales es/en; CON migración; aun sin push al cerrar este texto)
IMPLEMENTATION_COMMIT_B2 = eda0d01cb09719fb4252d7a9d73fc96ac3ef18fe  (corto eda0d01; fase B2, DEC-06 fase 1 ratificada el 25-12-2026: el despacho de pollitos declara su granja destino propia, RR-42; backend/app/operations/{validators.py,service.py} y frontend/src/pages/operations/{operationPayload.ts,OperationFormPage.tsx} más locales es/en; SIN migración; aún sin push al cerrar este texto)
IMPLEMENTATION_COMMIT_C = 7158d26b849c55aaead95c035593d7f8b79f0ef3  (corto 7158d26; fase C, DEC-02 fase 1 ratificada el 25-12-2026 con el levantamiento expreso de GA-REM-005 y OD-19 §18 solo para la cantidad de las filas de la recolección de huevos no aprobada: la cantidad de las filas de huevos de una recolección no aprobada se corrige con traza, RR-43; backend/app/corrections/service.py y frontend/src/utils/correctionFields.ts, frontend/src/pages/review/CorrectionForm.tsx más locales es/en; SIN migración; aún sin push al cerrar este texto)
FINAL_SHA = véase el informe de la conversación (un archivo no puede contener su propio SHA)
REMOTE_DEVELOP_SHA / REMOTE_SHA_MATCH = véase el informe de la conversación
MAIN_SHA = 81ef5c795c34d8bea9ea568bed1134c026f66842  (sin cambios)
```

## Decisiones (DEC-12 y la parte común de DEC-09 ratificadas e implementadas el 22-12-2026; DEC-04, DEC-08 y DEC-13 el 23-12-2026; DEC-11, DEC-10, DEC-06 fase 1 y DEC-02 fase 1 el 25-12-2026; las demás, pendientes)

Hallazgo previo: **ninguna de las nueve queda resuelta por un contrato ya aprobado** (`FICHAS_CONSOLIDADAS_V2.md` §1). Detalle por fila en `MATRIZ_APROBACION_V2.csv`.

```text
DEC02: RECOMMENDATION = fase 1 correcciones gobernadas de huevos no aprobados · APPROVED_CONTRACT = PARTIAL_ADJACENT (levantamiento expreso de GA-REM-005 y OD-19 §18, SOLO para la cantidad de las filas de la recolección de huevos no aprobada; acotado: esas reglas siguen vigentes para todo lo demás, que se rige por RR-43) · CLIENT_CONFIRMATION_REQUIRED = SI (pendiente de confirmación del cliente, sin bloquear lo implementado: umbral de aprobación y correcciones reales que se hacen hoy en el proceso; y la fase 2) · OWNER_RATIFICATION = RATIFIED 25-12-2026 (fase 1, instrucción de la responsable técnica: opción recomendada de la ficha) · IMPLEMENTATION_READY = YES (fase 1) · IMPLEMENTED la FASE 1 en 7158d26 (RR-43, sin migración: se corrige solo egg_movements[<id>].quantity y solo en eventos egg_collection en estado corregible; el original es inmutable en el CorrectionLog con valor anterior y nuevo, tipo y motivo obligatorios, permiso corrections:correct, revisión por otro usuario, auditoría y nueva revisión; BR-02 rechaza el saldo fértil imposible, solo filas fértiles y solo al bajar; RR-43 se evalúa por tipo de evento antes de buscar la fila y rechaza la corrección de la cantidad de huevos en cualquier otro evento; el tipo de huevo no se corrige; aislamiento por empresa y permiso propio) · la FASE 2 (reverso/compensación de eventos aprobados, cadena despacho→recepción→carga y copias de cantidad de los lotes de trazabilidad EggBatch): PENDING y NO implementada
DEC04: RECOMMENDATION = incubadora en carga / nacedora en transferencia, de la planta del evento, solo nuevos · APPROVED_CONTRACT = NONE (SPEC 021 B5 solo diseño) · CLIENT_CONFIRMATION_REQUIRED = SI (máquinas cargadas en el maestro de todas las plantas; eventual excepción «máquina no identificada», hoy inexistente) · OWNER_RATIFICATION = RATIFIED 23-12-2026 · IMPLEMENTATION_READY = YES · IMPLEMENTED en d2c4a3c (RR-37); el TOPE DE TRANSFERENCIA sigue PENDING (no ratificado ni implementado)
DEC06: RECOMMENDATION = destino por tipo: granja propia (fase 1) o externo catalogado (fase 2) · APPROVED_CONTRACT = PARTIAL_ADJACENT (OD-10.b entre unidades) · CLIENT_CONFIRMATION_REQUIRED = SI (solo la fase 2: ventas a terceros y catálogo de externos) · OWNER_RATIFICATION = RATIFIED 25-12-2026 (fase 1, instrucción de la responsable técnica: opción recomendada de la ficha) · IMPLEMENTATION_READY = YES (fase 1) · IMPLEMENTED la FASE 1 en eda0d01 (RR-42, sin migración: el alta de chick_dispatch exige destination_farm_id de una granja de la empresa; la granja ajena o inexistente sigue siendo BR-07; RR-42 antes que el saldo BR-04; PUT no retroactivo, solo impide retirar un destino ya declarado) · la FASE 2 (destinatario externo y catálogo de externos): PENDING y NO implementada
DEC08: RECOMMENDATION = planta incubadora como ubicación operativa del lote de incubadora (columna opcional lots.hatchery_id, índice y migración aditiva j5e6f7a8b9c0) · APPROVED_CONTRACT = NONE · CLIENT_CONFIRMATION_REQUIRED = SI (cambio de planta o reparto entre plantas del lote; consulta a la base real de lotes manuales que usan una granja que «representa» la planta; revisión del resumen de la migración en UAT/producción) · OWNER_RATIFICATION = RATIFIED 23-12-2026 · IMPLEMENTATION_READY = YES · IMPLEMENTED en 1aa2236 (RR-39)
DEC09: RECOMMENDATION = UNKNOWN rechazado; KNOWN_ZERO solo si el proceso lo confirma; POSITIVE válida · APPROVED_CONTRACT = NONE (analogías UNKNOWN y RR-29) · SI · OWNER_RATIFICATION = RATIFIED 22-12-2026 SOLO EN LA PARTE COMÚN (rechazar una recolección sin ninguna cantidad informada) e IMPLEMENTED en e2b15db (RR-36) · KNOWN_ZERO y alternativa B («al menos una cantidad > 0»): PENDING y NO implementadas · el cero explícito sigue aceptado
DEC10: RECOMMENDATION = destino por tipo y transporte obligatorio hacia planta incubadora, una sola solución con DEC-11 · APPROVED_CONTRACT = NONE · CLIENT_CONFIRMATION_REQUIRED = SI · OWNER_RATIFICATION = RATIFIED 25-12-2026 (instrucción de la responsable técnica: opción recomendada de la ficha) · IMPLEMENTATION_READY = YES · IMPLEMENTED en ad92aca (RR-41); el TOPE DE TRANSFERENCIA sigue PENDING (no ratificado ni implementado)
DEC11: RECOMMENDATION = «Planta incubadora destino» con integridad referencial; la entidad destino no es una máquina · APPROVED_CONTRACT = NONE · CLIENT_CONFIRMATION_REQUIRED = NO (consulta a la base real: cuántos despachos históricos guardan una máquina como destino) · OWNER_RATIFICATION = RATIFIED 25-12-2026 (instrucción de la responsable técnica: opción recomendada de la ficha) · IMPLEMENTATION_READY = YES · IMPLEMENTED en ad92aca (RR-40, migración k6f7a8b9c0d1)
DEC12: RECOMMENDATION = un validador y un componente; al menos un parámetro válido; obligatoriedad según procedimiento aprobado · APPROVED_CONTRACT = PARTIAL_ADJACENT (SPEC 015 D3, RR-28) · CLIENT_CONFIRMATION_REQUIRED = SI (solo la lista de parámetros que deberían ser obligatorios: hoy ninguno lo es) · OWNER_RATIFICATION = RATIFIED 22-12-2026 · IMPLEMENTATION_READY = YES · IMPLEMENTED en e2b15db (RR-35)
DEC13: RECOMMENDATION = evento nuevo de la planta del lote; si no la indica hereda la del lote; BR-08 no exige granja/galpón a los dos eventos de incubadora de un lote con planta; marca derivada de solo lectura hatchery_review_required; no retroactivo salvo que cambie el lote · APPROVED_CONTRACT = NONE · SI · OWNER_RATIFICATION = RATIFIED 23-12-2026 · IMPLEMENTATION_READY = YES · IMPLEMENTED en 1aa2236 (RR-38)
DEC14: RECOMMENDATION = contención C-1/C-2 y después modelo A (plataforma) o C (híbrido) · APPROVED_CONTRACT = NONE · SI (consulta a la base real) · OWNER_RATIFICATION = PENDING (la contención C-1/C-2 sí fue autorizada y aplicada el 22-12-2026; el modelo definitivo sigue pendiente) · IMPLEMENTATION_READY = NO
```

**Nada de esto cambió el 22-12-2026 por la contención.** Lo ejecutado de la contención fue únicamente lo recomendado que **no** requiere ratificación de dominio: el seguimiento de frontend (`9215a09`) y la contención menor C-3 (`ab05da2`). Una petición general de «ejecutar lo recomendado» **no equivale a ratificar** ninguna de las nueve decisiones ni DEC-14: el mandato exige ratificación expresa de cada una y varias requieren confirmación del cliente (máquinas cargadas, jornadas con producción cero, ventas a terceros, «centro de clasificación», parámetros de inspección, lotes manuales con granja ficticia).

**Lo único que cambió el 22-12-2026 por ratificación expresa:** por mensaje en la sesión, a través de la responsable técnica, la propietaria respondió «sí» exactamente a **DEC-12** (un solo validador de la inspección de transporte) y a la **parte común de DEC-09** (rechazar una recolección de huevos sin ninguna cantidad informada), tal como constaban en las fichas y **sin tocar las demás**. Ambas quedaron implementadas en `e2b15db` (`RR-35` y `RR-36`, sin migración). **No ratificado y no implementado:** el estado `KNOWN_ZERO` («jornada sin producción») y la alternativa B («al menos una cantidad > 0») de DEC-09, hacer obligatorio cualquier parámetro de inspección, DEC-04 (máquina obligatoria) y DEC-02, 06, 08, 10, 11, 13 y 14.

## Fase B1 ejecutada (22-12-2026)

```text
PHASE_B1 = PARCIAL el 22-12-2026 · COMPLETAS: DEC-12 y parte común de DEC-09 · PENDIENTES entonces: DEC-04 (no ratificada) y KNOWN_ZERO / alternativa B de DEC-09  [DEC-04 se completó el 23-12-2026: véase «Fase B1 — DEC-04 ejecutada»]
IMPLEMENTATION_SHA_B1 = e2b15dbbe4bd0124beec278ce23041712a6efe1f  (develop, sin migración)
NEW_MIGRATIONS_B1 = 0
RULE_CODES = RR-35 (inspección de transporte sin contenido válido) · RR-36 (recolección sin ninguna cantidad informada) — códigos nuevos, elegidos y registrados en este trabajo
```

**Hechos ratificados (22-12-2026, mensaje en la sesión).** DEC-12: un solo validador de la inspección de transporte; una inspección es válida con **al menos un parámetro** de los seis con valor dentro de rango y un formulario vacío no cuenta; ningún campo se hace obligatorio; `SPEC 015 D3` (transporte opcional en salida de aves) se conserva. DEC-09, parte común: una recolección de huevos **sin ninguna cantidad informada** se rechaza; el **cero explícito sigue aceptado** (la regla es «ninguna cantidad informada», no «al menos una cantidad > 0»).

**Implementado en `e2b15db`.**

- `backend/app/operations/validators.py`: `INSPECCION_DE_TRANSPORTE` con los seis parámetros y sus rangos (`density` 0–1000, `temperature` 0–50 °C, `duration_min` 0–2880 min, y los categóricos estado de jaulas, ventilación e higiene); el **validador único** `inspeccion_de_transporte_con_contenido`; `declara_inspeccion_de_transporte`; `validate_contenido_de_inspeccion`, que exige ≥1 parámetro válido al evento `transport_inspection` y valida `bird_exit`/`egg_dispatch` **solo si declaran alguna clave `transport_*`** (transporte opcional, `SPEC 015 D3`), con las observaciones y la evidencia **sin** sustituir a los parámetros (`RR-35`); y `cantidad_informada_de_huevo` + `validate_cantidades_de_recoleccion` (`RR-36`), que distinguen «quantity declarada» de «quantity omitida» por `model_fields_set` de pydantic v2.
- `backend/app/operations/service.py`: alta y edición; guarda que impide que editar **solo** las observaciones de un `bird_exit`/`egg_dispatch` legado (cuyo formulario guardó las claves `transport_*` en blanco) reevalúe `RR-35`; el bloque de `extra_data` sí valida siempre.
- Frontend: `frontend/src/pages/operations/transportInspection.ts` (espejo del validador y de los rangos, `errorDeInspeccionDeTransporte`, `sinParametrosVaciosDeInspeccion`), `TransportInspectionFields.tsx` (**componente único** usado en la salida de aves, el despacho de huevos y el evento `transport_inspection`), `operationPayload.ts` (`errorDeRecoleccionSinCantidad`), compuertas en `OperationFormPage.tsx` e i18n es/en (`operations.transportInspectionRequired`, `transportParamOutOfRange`, `transportParamNotANumber`, `eggCollectionQuantityRequired`).
- Dos pruebas existentes se ajustaron **sin debilitarlas**: `frontend/src/pages/operations/__tests__/r190.locationEventsHouse.test.tsx` (`AC-R190-08b` añade el paso mínimo de un parámetro válido, porque ahora enviar la inspección de transporte vacía se rechaza) y `frontend/src/__tests__/r220.loteB10.test.tsx` (sus guardas textuales se mueven al componente, que es donde vive el formulario).

**Pruebas.**

```text
B1_BACKEND_TARGETED = PASS  (backend/tests/test_b1_dec12_dec09_inspection_collection.py: 47 casos —37 de DEC-12/RR-35 y 6 de DEC-09/RR-36 contando los parametrize—; RED sobre el código antiguo: 27 fallidos / 20 pasan; GREEN 47 passed; evidencia B1-backend-targeted.log, commit e2b15db)
B1_FRONTEND_TARGETED = PASS  (frontend/src/pages/operations/__tests__/b1.dec12.dec09.inspectionCollection.test.tsx: 36 casos —31 + DEC12-26..30—; evidencia B1-frontend-targeted.log en e2b15db y, ya con los 36, S11-frontend-completo-b1.log)
B1_MUTATIONS = 15 aplicadas (10 backend, 5 frontend) · 14 KILLED de inmediato · 1 SURVIVED (F-M3, purga de claves transport_* vacías) -> se añadieron DEC12-26..30 -> KILLED (la matan las unitarias DEC12-26 y DEC12-27; las de asistente DEC12-29/30 no la matan); riesgo no alcanzable por la UI porque los inputs numéricos entregan NaN y se omiten; evidencia B1-mutaciones.log
B1_FULL_REGRESSION_BACKEND = PASS  (arnés completo: 2413 passed, 60 skipped, 0 failed, 0 errores, 45 min 28 s; antes 2366, más los 47 nuevos; evidencia S10-regresion-completa-b1.log)
B1_FULL_REGRESSION_FRONTEND = PASS  (vitest run completo: 140 archivos, 903 passed + 1 skipped; npx tsc -b rc=0; npx vite build OK —solo el aviso preexistente de Rollup—; evidencia S11-frontend-completo-b1.log)
```

**Limitación declarada (por diseño).** El backend sigue aceptando desde la API un `bird_exit`/`egg_dispatch` con claves `transport_*` todas vacías como **no** inspección solo cuando no hay ninguna clave; si hay una clave presente sin valor válido, se rechaza con `RR-35`. Es deliberado: es lo que separa «no se inspeccionó» de «se envió una inspección vacía».

**Observaciones abiertas (no bloquean lo implementado).**

- La **lista de parámetros de inspección que deberían ser obligatorios** sigue pendiente de que el cliente la confirme; hoy **ninguno** es obligatorio.
- La **unidad** del campo reutilizado `transport_density` en el despacho de huevos: el rótulo es «Huevos por bandeja» con rango 0–1000, pensado para aves/m². Es una reutilización, no una decisión de dominio nueva; queda anotada.
- `KNOWN_ZERO`, la alternativa B, DEC-04 y las demás decisiones seguían `PENDING` el 22-12-2026; **DEC-04 se ratificó e implementó el 23-12-2026** (`d2c4a3c`, `RR-37`; véase la sección «Fase B1 — DEC-04 ejecutada»), y `KNOWN_ZERO`, la alternativa B y las demás siguen `PENDING`.

## Fase B1 — DEC-04 ejecutada (23-12-2026)

```text
PHASE_B1 = COMPLETADA salvo el KNOWN_ZERO de DEC-09 · DEC-12 y parte común de DEC-09 el 22-12-2026 (e2b15db) · DEC-04 COMPLETA el 23-12-2026
IMPLEMENTATION_SHA_B1_DEC04 = d2c4a3c  (develop, sin migración, sin cambio de esquema)
NEW_MIGRATIONS_B1_DEC04 = 0
RULE_CODES_DEC04 = RR-37 (nuevo): «Seleccione la incubadora de la planta para registrar la carga de incubación» / «Seleccione la nacedora de la planta para registrar la transferencia a nacedora»
PENDING_AFTER_DEC04 = tope de transferencia (no ratificado ni implementado) · alternativa C · DEC-02, DEC-06, DEC-10, DEC-11, DEC-14 · KNOWN_ZERO/alternativa B de DEC-09  [DEC-08 y DEC-13 se completaron el 23-12-2026 en 1aa2236: véase «Fase A1 — DEC-08 y DEC-13 ejecutadas»]
```

**Hecho ratificado (23-12-2026, mensaje en la sesión: «ratifico»).** La propietaria, a través de la responsable técnica, ratificó **DEC-04 tal como constaba en las fichas**: la carga a incubadora exige **incubadora** y la transferencia a nacedora exige **nacedora** de la **planta del evento**, para **registros nuevos** y **sin retroactividad** (legado, carga inicial/cutover y edición no cambian; el contrato de edición no transporta `hatchery_params`), incubadora y nacedora **no intercambiables**, planta **derivada de la máquina** si el evento no la indica, y **sin «máquina no identificada»**. Con esta ratificación quedan ratificadas **DEC-12, la parte común de DEC-09 y DEC-04**.

**Implementado en `d2c4a3c` (`develop`, sin migración).**

- `backend/app/operations/validators.py`: `exigir_maquina_en_las_filas` y el código de regla nuevo **`RR-37`** con sus dos mensajes. Orden de reglas: en la transferencia, `RR-37` se evalúa **después** de `HS1-B4` (una transferencia sin cantidad sigue respondiendo por la cantidad); en la carga con cantidad 0 y sin incubadora gana `RR-37`; `BR-07` y el aislamiento por empresa (tenancy) **ganan** sobre `RR-37`.
- `backend/app/operations/service.py`: en el alta, la planta (`hatchery_id`) se **deriva de la máquina** cuando el evento no la indica.
- Frontend: `frontend/src/pages/operations/operationPayload.ts` (`errorDeMaquinaObligatoria`), `frontend/src/pages/operations/OperationFormPage.tsx` (compuerta y marca de obligatorio «Incubadora *» / «Nacedora *») y `frontend/public/locales/{es,en}/translation.json`.
- **Sin retroactividad:** los eventos legados y de carga inicial/cutover sin máquina siguen legibles y operables; la edición no reevalúa `RR-37` porque el contrato de edición no transporta `hatchery_params`.

**Pruebas.**

```text
DEC04_BACKEND_TARGETED = PASS  (backend/tests/test_b1_dec04_machine_required.py: 20 casos — 15 en d2c4a3c + DEC04-16 y DEC04-17 añadidos tras la mutación; 20 passed al reejecutar el archivo)
DEC04_FRONTEND_TARGETED = PASS  (frontend/src/pages/operations/__tests__/b2.dec04.machineRequired.test.tsx: 18 casos; evidencia B2-dec04-frontend-targeted.log)
DEC04_EXISTING_TESTS_ADAPTED = 13 archivos, SOLO en datos de montaje, sin debilitar aserciones: backend 11 (test_cutover_hatchery_v4, test_cutover_hatchery_v4_br03_unknown, test_cutover_v2_continuity, test_cutover_v2_red, test_edit_cancel_balance, test_egg_incubation_concurrency, test_egg_type_availability, test_kpi_hatchery, test_r194_hatchery_controls, test_tenancy_masters_certification_04, test_uat_hatchery_s1_validations) y frontend 2 (uatHS1.hatcheryForm, r194.hatcheryChain); ninguna prueba codificaba «la carga sin máquina se acepta» como regla de dominio
DEC04_MUTATIONS = 14 aplicadas (8 backend, 6 frontend) · 12 KILLED de inmediato · 2 SURVIVED (B-M6, orden RR-37 vs HS1-B4; B-M8, derivación de la planta desde la tabla de nacedoras) -> cerradas con DEC04-16 y DEC04-17 -> 14/14 KILLED; evidencia B2-mutaciones.log
DEC04_FULL_REGRESSION_BACKEND = PASS  (arnés completo: 2428 passed, 60 skipped, 0 failed, 35 min 52 s; antes 2413, más los 15 nuevos de d2c4a3c; DEC04-16/17 se verificaron después con la suite del archivo: 20 passed; evidencia S12-regresion-completa-dec04.log)
DEC04_FULL_REGRESSION_FRONTEND = PASS  (vitest run completo: 141 archivos, 921 passed + 1 skipped; npx tsc -b rc=0; npx vite build OK; evidencia S13-frontend-completo-dec04.log)
DEC04_E2E = PASS con arnés local (puertos 8099/5199, --workers=1): se adaptaron datos de montaje y un selector en test-support/e2e-api.ts (helper crearMaquinasDePlanta), test-support/cutover.ts, e2e/proceso-p05, p15, p20 (XPath robusto al asterisco), spec018, spec018d, spec018e y spec021; 38 passed / 0 failed en los 9 specs afectados + 8 passed en los 5 specs que comparten helpers; evidencia B2-dec04-e2e.log. UAT sigue inaccesible: no es E2E de UAT
```

**Observación de orden de reglas (esperada).** Una carga con cantidad y **sin** incubadora responde ahora `400 RR-37` antes que `BR-03` o `CUTOVER_BALANCE_INCOMPLETE`. Por eso los specs que esperaban esas reglas declaran la máquina, en lugar de cambiar la regla esperada.

**Pendientes del cliente (no bloquean lo implementado).**

- **Tope de transferencia**: sigue `PENDING`, no ratificado y no implementado.
- Confirmar que **todas las plantas tengan sus máquinas cargadas en el maestro**: una planta sin máquinas no podrá registrar cargas.
- Definir, si el proceso real lo necesita, una **excepción «máquina no identificada»** con su justificación (hoy no existe).
- Siguen `PENDING`: la alternativa C, DEC-02, 06, 10, 11, 14 y la parte `KNOWN_ZERO`/alternativa B de DEC-09. *(DEC-08 y DEC-13 se ratificaron e implementaron ese mismo día en `1aa2236`; véase la sección «Fase A1 — DEC-08 y DEC-13 ejecutadas (23-12-2026)».)*

## Fase A1 — DEC-08 y DEC-13 ejecutadas (23-12-2026)

```text
PHASE_A1 = COMPLETADA el 23-12-2026 (primera migración del plan)
IMPLEMENTATION_SHA_A1 = 1aa22368a4f75dc8e2d36bd000c411ce43045941  (corto 1aa2236; develop; CON migración)
NEW_MIGRATIONS_A1 = 1  (backend/alembic/versions/j5e6f7a8b9c0_dec08_dec13_lot_hatchery_plant.py; cabeza Alembic nueva j5e6f7a8b9c0, sobre i4d5e6f7a8b9; aditiva y reversible)
RULE_CODES_DEC08_DEC13 = RR-38 (nuevo): «La planta del evento no coincide con la planta del lote» · RR-39 (nuevo): «La planta solo puede asignarse a un lote de incubadora»
PENDING_AFTER_A1 = tope de transferencia (no ratificado ni implementado) · alternativa C · DEC-02, DEC-06, DEC-10, DEC-11, DEC-14 · KNOWN_ZERO/alternativa B de DEC-09
```

**Hecho ratificado (23-12-2026, mensaje en la sesión: «si ratifico»).** La propietaria, a través de la responsable técnica, ratificó **DEC-08 y DEC-13 como solución conjunta, tal como constaban en las fichas**: la **planta incubadora** es la ubicación operativa del lote de incubadora; columna **opcional** `lots.hatchery_id` (clave foránea a `hatcheries`, índice, migración aditiva `j5e6f7a8b9c0`, cabeza Alembic nueva, **sin granjas ficticias**); los **lotes existentes** quedan **sin planta** y legibles hasta que una persona autorizada la asigne; el **relleno** de la migración copia la planta **solo** de los lotes con aperturas de incubadora que apuntan a **una única** planta; **pertenencia** por empresa y **planta activa**; el **lote manual** puede crearse con o sin planta y con o sin granja/galpón; la **carga inicial (cutover)** rellena la planta desde la apertura; el **conflicto lote/evento** es **`RR-38`** (la planta efectiva de una fila es la informada o la de su máquina; si la fila no trae ninguna, **hereda la del lote**; **no retroactivo**: editar un evento histórico solo reevalúa `RR-38` si **cambia el lote**) y **`RR-39`** («La planta solo puede asignarse a un lote de incubadora»); **`BR-08`** no exige granja/galpón a `egg_reception_hatchery` ni a `chick_dispatch` de un lote con planta (los demás eventos y los lotes sin planta, **estrictos como antes**); marca derivada de **solo lectura** `hatchery_review_required` en el detalle del lote (eventos en más de una planta o en una distinta de la del lote; **no se reescribe nada**); **aislamiento** por empresa. Con esta ratificación quedan ratificadas **DEC-12, la parte común de DEC-09, DEC-04, DEC-08 y DEC-13**.

**Implementado en `1aa2236` (`develop`, con migración).**

- `backend/alembic/versions/j5e6f7a8b9c0_dec08_dec13_lot_hatchery_plant.py`: columna `lots.hatchery_id` **opcional** (`Integer`, nula), clave foránea `fk_lots_hatchery_id` a `hatcheries` e índice `ix_lots_hatchery_id`; relleno con un `UPDATE` correlacionado (`lots.hatchery_id IS NULL` y `COUNT(DISTINCT ho.hatchery_id) = 1`), de modo que **no** se pisa una planta ya declarada y un lote con aperturas en **dos** plantas queda nulo en lugar de adivinar; `downgrade()` retira índice, clave foránea y columna. `upgrade()` imprime «lotes con planta copiada de su apertura: N».
- `backend/app/masters/models.py`: `Lot.hatchery_id`.
- `backend/app/lots/{schemas,service,router}.py`: asignación y cambio de planta con **pertenencia** por empresa y **planta activa**; `RR-39` (solo un lote de incubadora puede llevar planta); lote manual con o sin planta y con o sin granja/galpón; marca derivada `hatchery_review_required` calculada al leer el detalle (`router.py`), **sin escribir nada**.
- `backend/app/operations/{service,validators}.py`: `_planta_del_lote`, `_planta_efectiva_de_la_fila`, `_exigir_planta_del_evento_igual_a_la_del_lote` (`RR-38`) y `validate_farm_house(..., lote_con_planta)` (relajo de `BR-08` acotado a `egg_reception_hatchery` y `chick_dispatch` de un lote con planta).
- `backend/app/cutover/service.py` (`_lote`): la **carga inicial** rellena la planta del lote desde la apertura de incubadora.
- Frontend: `LotFormPage.tsx`, `LotDetailPage.tsx` (asignar planta y aviso de la marca), `OperationFormPage.tsx`, `operationPayload.ts` (`errorDePlantaDelLote`), `types/domain.types.ts` y locales es/en.
- **Nota técnica.** `operational_events` **no** tiene columna de planta: la planta de un evento vive en `hatchery_params.hatchery_id`, y por eso `RR-38` y la marca miran esas filas. La **planta destino del despacho de huevos** (DEC-10/DEC-11) sigue pendiente y no se tocó.

**Pruebas.**

```text
DEC08_BACKEND_TARGETED = PASS  (backend/tests/test_a1_dec08_dec13_lot_plant.py: 11 casos; backend/tests/test_a1_dec08_dec13_event_plant.py: 15 casos — 13 en la implementación + dec08_23, el PUT que cambia el lote a otra planta responde RR-38, y dec08_24, el relajo de BR-08 no alcanza a otros eventos, añadidos tras las mutaciones supervivientes M4/M5)
DEC08_FRONTEND_TARGETED = PASS  (frontend/src/pages/lots/__tests__/a1.dec08.lotPlant.test.tsx: 10 casos; frontend/src/pages/operations/__tests__/a1.dec08.eventPlant.test.tsx: 11 casos)
DEC08_E2E_TARGETED = PASS  (e2e/spec022-dec08-lote-con-planta.spec.ts: 5 casos)
DEC08_EXISTING_TESTS_ADAPTED = solo montaje o cambio legítimo de contrato: guardas de cabeza Alembic en backend/tests/test_company_catalog.py y backend/tests/test_population_invariant.py (nueva cabeza j5e6f7a8b9c0); backend/tests/test_uat_hatchery_s1_closure.py::test_x04_el_lote_de_carga_inicial_* fijaba que un lote de carga inicial sin granja NO podía registrar recepción ni despacho —el defecto que DEC-08 corrige— y se renombró a ..._con_planta_registra_recepcion_y_despacho_sin_granja (las otras dos X-04 intactas: el lote sin planta sigue estricto); el caso de cutover de las pruebas nuevas barre su propia área sembrada para no contaminar test_areas
DEC08_MUTATIONS = backend 19 sub-mutaciones (B3-mutaciones-backend.log): 17 muertas de inmediato · 2 supervivientes (M4, PUT que reasigna el lote sin reevaluar RR-38; M5, relajo de BR-08 sin acotar al tipo de evento) cerradas con dec08_23 y dec08_24, más M14c y M15 ejecutadas después -> 19/19 muertas · frontend 17 mutaciones (B3-mutaciones-frontend.log) 17/17 muertas · TOTAL 36/36 muertas
DEC08_FULL_REGRESSION_BACKEND_FIRST = 2455 passed, 60 skipped, 2 failed (test_areas por un área huérfana de una prueba nueva, y el X-04 antes descrito; ambos corregidos SOLO en pruebas; evidencia S14-regresion-completa-dec08.log)
DEC08_FULL_REGRESSION_BACKEND = PASS  (POSTERIOR a las mutaciones: 2459 passed, 60 skipped, 0 failed, 33 min 20 s; antes 2428; evidencia S16-regresion-postmutacion-dec08.log)
DEC08_FULL_REGRESSION_FRONTEND = PASS  (vitest run completo: 143 archivos, 942 passed + 1 skipped; antes 921; npx tsc -b rc=0; npx vite build OK; evidencia S15-frontend-completo-dec08.log. La 1.ª corrida mostró un error no capturado de temporizador de Toast al cerrar el entorno en r190.locationEventsHouse, NO reproducible: 2.ª y 3.ª corridas limpias)
DEC08_E2E = PASS con arnés local (B3-dec08-e2e.log): 11 specs, 59 passed, 0 failed — p05 8, p15 4, p16-cutover-hatchery 1, p20 2, spec018 6, spec018d 4, spec018e 1, spec021 9, p03-curvas-ui 13, p11-activacion-manual 6, spec022 5; NINGÚN spec existente necesitó adaptación; los E2E regeneraron 22 archivos históricos de evidencia bajo audit/, restaurados con git restore antes de commitear. UAT sigue inaccesible: no es E2E de UAT
DEC08_SECRETS_SCAN = 0 coincidencias
```

**Observaciones (no bloquean lo implementado).**

- **Orden de reglas.** En el alta, `RR-38` se evalúa **después** de `BR-07`, `RR-37` y los equipos de incubación, y **antes de cualquier escritura** (`db.add`): una negativa no deja evento ni hijos. En el `PUT` solo se evalúa cuando el lote **cambia de verdad** (las filas de `hatchery_params` ya persistidas son la planta del evento, porque el contrato de edición no las transporta); un evento histórico con filas en otra planta sigue editándose en sus demás campos. `RR-39` acompaña a la pertenencia de la planta en el alta y el cambio de planta del lote.
- **X-04.** La prueba `test_uat_hatchery_s1_closure.py::test_x04_el_lote_de_carga_inicial_sin_granja_no_registra…` fijaba como contrato lo que DEC-08 declara defecto; se renombró a `..._con_planta_registra_recepcion_y_despacho_sin_granja` y las otras dos X-04 quedan intactas: un lote **sin** planta sigue exigiendo granja y galpón.
- **Marca derivada, no dato.** `hatchery_review_required` se calcula al leer el detalle del lote y **no reescribe** nada: señala lotes con eventos en más de una planta o en una distinta de la del lote.
- **La planta del evento vive en `hatchery_params`.** `operational_events` no tiene columna de planta; `RR-38` y la marca leen `hatchery_params.hatchery_id`, que es donde el evento guarda su planta (o la de su máquina).
- **DEC-11 sigue pendiente.** La planta **destino** del despacho de huevos y el destino/transporte del despacho (DEC-10/DEC-11, fase A2) no se tocaron; `operational_events.destination_hatchery_id` no existe todavía.
- **Riesgo declarado de los lotes manuales sin planta.** Los lotes de incubadora manuales que hoy usan una granja que «representa» la planta quedan **sin planta** hasta que una persona autorizada la asigne en el detalle del lote; no se dedujo la planta de la granja ni del galpón, y no se crearon granjas ficticias. La consulta a la base real para medir cuántos son no se pudo hacer (sin acceso a datos reales).
- **`PUT` que cambia de planta.** Hoy un lote puede cambiar de planta por `PUT`; el cambio se permite y la marca `hatchery_review_required` señala los eventos que quedaron en otra planta. Si el cliente confirma que un lote no puede cambiar de planta (o que puede repartirse entre plantas), se ajusta después.
- **UAT y producción.** No se ejecutó nada contra UAT (caído) ni producción; en ambos entornos, tras aplicar `j5e6f7a8b9c0`, los lotes de carga inicial existentes quedarán con la planta de su apertura: revisar el resumen que imprime la migración.

**Pendientes del cliente (no bloquean lo implementado).**

- Si un lote puede **cambiar de planta o repartirse entre plantas**.
- La **consulta a la base real** de cuántos lotes de incubadora manuales usan una granja que «representa» la planta.
- En UAT/producción, revisar el resumen de la migración («lotes con planta copiada de su apertura: N») tras aplicarla.
- Siguen `PENDING`: el **tope de transferencia**, la alternativa C, DEC-02, 06, 10, 11, 14 y la parte `KNOWN_ZERO`/alternativa B de DEC-09. *(DEC-10 y DEC-11 se ratificaron e implementaron el 25-12-2026 en `ad92aca`; véase la sección «Fase A2 — DEC-11 / DEC-10 (despacho de huevos con destino y transporte)».)*

## Fase A2 — DEC-11 / DEC-10 (despacho de huevos con destino y transporte)

```text
PHASE_A2 = COMPLETADA el 25-12-2026 (segunda migración del plan)
IMPLEMENTATION_SHA_A2 = ad92aca  (rama develop; CON migración; aún sin push al cerrar este texto)
NEW_MIGRATIONS_A2 = 1  (backend/alembic/versions/k6f7a8b9c0d1_dec11_dec10_event_destination_hatchery.py; cabeza Alembic nueva k6f7a8b9c0d1, down_revision j5e6f7a8b9c0; aditiva, sin relleno masivo; el downgrade falla si hay filas no nulas)
RULE_CODES_DEC11_DEC10 = RR-40 (nuevo): «Indique el destino del despacho de huevos» · RR-41 (nuevo): «El transporte es obligatorio cuando los huevos se despachan a una planta incubadora»
HARNESS_GUARDS = cabeza Alembic k6f7a8b9c0d1 · rutas 244 (sin cambio) · tablas 65 (sin cambio)
PENDING_AFTER_A2 = tope de transferencia (no ratificado ni implementado) · alternativa C · DEC-02, DEC-06, DEC-14 · KNOWN_ZERO/alternativa B de DEC-09  [DEC-06 fase 1 se completó el 25-12-2026 en eda0d01: véase «Fase B2 — DEC-06 fase 1 (despacho de pollitos con granja destino)»]
```

**Hecho ratificado (25-12-2026, instrucción en la sesión: «no me sigas preguntando… claro que ratificas…»).** La responsable técnica ratificó **DEC-11 y DEC-10 como una sola solución, tal como constaban en las fichas**: **la opción recomendada**. El **despacho de huevos (`egg_dispatch`) declara su destino** —**planta incubadora** o **granja**— y el **transporte es obligatorio** cuando los huevos se despachan a una **planta incubadora**. Con esta ratificación quedan ratificadas **DEC-12, la parte común de DEC-09, DEC-04, DEC-08, DEC-13, DEC-11 y DEC-10**.

**Implementado en `ad92aca` (`develop`, con migración).**

- `backend/alembic/versions/k6f7a8b9c0d1_dec11_dec10_event_destination_hatchery.py`: columna `operational_events.destination_hatchery_id` **opcional** (`Integer`, nula), clave foránea `fk_operational_events_destination_hatchery_id` a `hatcheries.id` e índice `ix_operational_events_destination_hatchery_id`; **sin relleno masivo** —ninguna fila histórica se modifica y la columna queda nula en todo el histórico, que es el estado honesto: no se inventa un destino que el registro no declaró—; `downgrade()` retira índice, clave foránea y columna y **se detiene si hay filas no nulas** (borrarlas sería perder el destino que los despachos nuevos sí declararon).
- `backend/app/operations/models.py` (`OperationalEvent.destination_hatchery_id`), `schemas.py`, `validators.py` (`destino_del_despacho_de_huevos` con **`RR-40`** «Indique el destino del despacho de huevos» y **`RR-41`** «El transporte es obligatorio cuando los huevos se despachan a una planta incubadora»), `service.py` y `enrichment.py` (lectura del histórico con `planta_destino` / `planta_destino_nombre`, deducidos de la máquina que el registro guardó en `hatchery_params[0].incubator_id`).
- Frontend: `OperationFormPage.tsx` («Tipo de destino»: **Planta incubadora** por defecto / **Otro destino (granja)**; con planta se envía `destination_hatchery_id` y el **transporte es obligatorio**; con granja se envía `destination_farm_id` y el transporte es opcional; **ya no se envía `incubator_id`**), `operationPayload.ts` (`errorDeDestinoDeDespacho`), `OperationDetailPage.tsx` (fila «Planta incubadora destino»), `types/domain.types.ts` y locales es/en.
- **Alcance ratificado e implementado:** **solo altas nuevas** del evento `egg_dispatch` y **sin retroactividad** (el `PUT` no reevalúa `RR-40`/`RR-41`: editar un despacho histórico no lo cambia); los registros históricos con una máquina se **leen** deduciendo su planta, **sin transformarse**; **sin recepción automática**; el **emparejamiento despacho↔recepción por `destination_farm_id` no cambia**; planta de la empresa y **planta activa**; `destination_plant_id` **no** se toca (apunta a `processing_plants`, la planta de beneficio).
- **«Centro de clasificación»:** entidad **no definida en el dominio** por lo que **no se crea**; en su lugar el formulario ofrece «**Otro destino (granja)**».

**Pruebas.**

```text
DEC11_DEC10_BACKEND_TARGETED = PASS  (backend/tests/test_a2_dec11_dec10_egg_dispatch.py: 18 casos)
DEC11_DEC10_FRONTEND_TARGETED = PASS  (frontend/src/pages/operations/__tests__/a2.dec11.dec10.eggDispatch.test.tsx: 15 casos)
DEC11_DEC10_E2E_TARGETED = PASS  (e2e/spec023-dec11-dec10-despacho-huevos.spec.ts: 5 casos)
DEC11_DEC10_EXISTING_TESTS_ADAPTED = solo montaje o cambio legítimo de contrato: e2e proceso-p02, p04 y p10 (declaran el destino del despacho), test-support/e2e-api.ts, frontend b1.dec12.dec09.inspectionCollection / b2.dec04.machineRequired / r190.locationEventsHouse, backend test_b1_dec12_dec09_inspection_collection y test_cutover_v2_continuity, y las guardas de cabeza Alembic de backend/tests/test_company_catalog.py y backend/tests/test_population_invariant.py (nueva cabeza k6f7a8b9c0d1)
DEC11_DEC10_MUTATIONS = 16 de 16 muertas: backend M1..M8 (propiedad/activo de planta, incubadora-de-la-planta, RR-41, RR-40, derivación legacy, orden frente al saldo BR-02, retroactividad en el PUT, nombre de planta) y frontend F1..F8 (compuerta RR-40, transporte obligatorio, incubator_id residual, limpieza al cambiar de tipo, tipo por defecto, transporte para granja, detalle de planta, asterisco). M9 (tenencia de la granja destino) NO es código nuevo: ya la cubre verificar_ubicacion (tenancy.py) y sus pruebas existentes
DEC11_DEC10_FULL_REGRESSION_BACKEND_PREVIOUS = 2476 passed, 60 skipped, 1 failed (S18-regresion-completa-a2.log); el fallo, backend/tests/test_traceability.py::test_rc04_el_vinculo_une_dos_lotes_distintos, es un fallo de aislamiento de prueba por una granja sembrada compartida y se corrigió SOLO en pruebas
DEC11_DEC10_FULL_REGRESSION_FRONTEND_PREVIOUS = PASS  (vitest run completo: 144 archivos, 957 passed + 1 skipped; evidencia S17-frontend-completo-a2.log)
DEC11_DEC10_POST_MUTATION_REGRESSION = PASS  (backend 2477 passed, 60 skipped en 45m15s, S19; frontend 144 archivos, 957 passed + 1 skipped, tsc -b rc=0, vite build OK, S20; E2E spec023 5 passed, p02 9 passed, p04 9 passed, p10 5 passed, S21; mutaciones 16 de 16 muertas en A2-mutaciones.md)
```

**Observaciones (no bloquean lo implementado).**

- **Sin retroactividad por diseño.** `RR-40`/`RR-41` viven en las rutas de alta: el `PUT` no las reevalúa, de modo que un despacho histórico —o incluso uno creado antes de la regla— se sigue editando en sus demás campos.
- **El histórico se deduce, no se reescribe.** `planta_destino` / `planta_destino_nombre` se calculan al leer desde la máquina que el registro guardó; no se casa nada por nombre ni se transforma ninguna fila.
- **La planta destino vive en su propia columna.** A diferencia de la planta del evento (que sigue en `hatchery_params.hatchery_id`), el destino del despacho tiene columna propia en `operational_events`, que es la que faltaba.
- **`destination_plant_id` intacto.** La columna del mismo nombre en apariencia apunta a `processing_plants` (planta de beneficio) y es otra cosa.

**Pendientes del cliente (no bloquean lo implementado).**

- La **consulta a la base real** de cuántos despachos de huevos guardan una máquina como destino (se leen deduciendo su planta y **no se transforman**).
- El **tope de transferencia** de DEC-04 y el **contrato del `KNOWN_ZERO`**/alternativa B de DEC-09, que dependen de datos del cliente: el primero no está ratificado ni implementado y el segundo necesita que el proceso productivo confirme si existen jornadas sin producción declarada.
- Siguen `PENDING`: la alternativa C y **DEC-02, 06 y 14**, que continúan en sus fases **B2, C y D**. *(DEC-06 fase 1 se ratificó e implementó ese mismo 25-12-2026 en `eda0d01`; véase la sección siguiente.)*

## Fase B2 — DEC-06 fase 1 (despacho de pollitos con granja destino)

```text
PHASE_B2 = COMPLETADA en su fase 1 el 25-12-2026 (sin migración)
IMPLEMENTATION_SHA_B2 = eda0d01  (eda0d01cb09719fb4252d7a9d73fc96ac3ef18fe; rama develop; SIN migración; aún sin push al cerrar este texto)
NEW_MIGRATIONS_B2 = 0  (la columna operational_events.destination_farm_id ya existía)
RULE_CODES_DEC06 = RR-42 (nuevo): «Indique la granja destino del despacho de pollitos»
HARNESS_GUARDS = cabeza Alembic k6f7a8b9c0d1 (sin cambio) · rutas 244 (sin cambio) · tablas 65 (sin cambio)
PENDING_AFTER_B2 = fase 2 de DEC-06 (destinatario externo y catálogo de externos: depende de que el cliente confirme ventas a terceros) · tope de transferencia (no ratificado ni implementado) · alternativa C · DEC-02 · DEC-14 · KNOWN_ZERO/alternativa B de DEC-09
```

**Hecho ratificado (25-12-2026, instrucción en la sesión de la responsable técnica: la opción recomendada de la ficha).** La propietaria, a través de la responsable técnica, ratificó **DEC-06 fase 1 tal como constaba en la ficha**: el **despacho de pollitos (`chick_dispatch`) declara su granja destino**, y esa granja es **propia** (de la empresa del evento). Con esta ratificación quedan ratificadas **DEC-12, la parte común de DEC-09, DEC-04, DEC-08, DEC-13, DEC-11, DEC-10 y DEC-06 (fase 1)**.

**Implementado en `eda0d01` (`develop`, sin migración).**

- `backend/app/operations/validators.py`: `MENSAJE_DESPACHO_DE_POLLITOS_SIN_DESTINO` y `exigir_destino_del_despacho_de_pollitos`, con el código de regla nuevo **`RR-42`** («Indique la granja destino del despacho de pollitos»). La pertenencia de la granja a la empresa **no** se comprueba ahí: la verifica `verificar_ubicacion` (`backend/app/tenancy.py`, `BR-07` «Granja destino no encontrado»), que ya existía.
- `backend/app/operations/service.py`: en el **alta**, la llamada en la rama `CHICK_DISPATCH` va **antes** de `validate_chick_dispatch` (sin destino el rechazo es `RR-42` y **no** el saldo `BR-04`) y **antes de cualquier `db.add`** (una negativa no deja evento ni hijos); en el **`PUT`**, la guarda solo exige destino cuando el despacho **ya declaraba** uno (`"destination_farm_id" in cambios and event.destination_farm_id is not None`).
- Frontend: `frontend/src/pages/operations/operationPayload.ts` (`errorDeDestinoDeDespachoDePollitos`, espejo en cliente de la regla, solo para `chick_dispatch` y con `idDeclarado`), `frontend/src/pages/operations/OperationFormPage.tsx` («Granja destino» con **asterisco** de obligatorio y compuerta de envío que corta sin petición; el servidor sigue siendo la autoridad final) y `frontend/public/locales/{es,en}/translation.json` (`operations.chickDispatchDestinationRequired`).
- **Alcance ratificado e implementado:** el **alta** de `chick_dispatch` exige `destination_farm_id` de una **granja de la empresa**; la granja **ajena o inexistente** sigue siendo **`BR-07`** (`verificar_ubicacion`, `tenancy.py`) —`RR-42` **no sustituye** a la tenencia, se le suma—; **`RR-42` se evalúa antes que el saldo (`BR-04`)**; **`PUT` no retroactivo**: los despachos **históricos sin destino** siguen editándose (incluso **reenviando `destination_farm_id` nulo de forma explícita**) y solo se impide **retirar** un destino ya declarado; **`ChickBatch`/trazabilidad no cambian** (el vínculo se crea cuando existe recepción de aves en la granja destino, como antes); **sin migración** (cabeza Alembic `k6f7a8b9c0d1`, rutas 244, tablas 65). **La fase 2 (destinatario externo y catálogo de externos) no se implementa:** depende de que el cliente confirme ventas a terceros.

**Pruebas.**

```text
DEC06_BACKEND_TARGETED = PASS  (backend/tests/test_b2_dec06_chick_dispatch_destination.py: 11 casos — dec06_01..dec06_10 más dec06_07b, añadido tras la mutación M4)
DEC06_FRONTEND_TARGETED = PASS  (frontend/src/pages/operations/__tests__/b2.dec06.chickDispatchDestination.test.tsx: 8 casos)
DEC06_E2E_TARGETED = PASS  (e2e/spec024-dec06-despacho-pollitos.spec.ts: 4 casos)
DEC06_EXISTING_TESTS_ADAPTED = solo montaje —granja destino propia por despacho de pollitos, nunca la granja sembrada compartida—: backend test_a1_dec08_dec13_event_plant, test_cutover_v2_continuity, test_edit_cancel_balance, test_egg_incubation_concurrency, test_population_invariant y test_uat_hatchery_s1_corrections; E2E proceso-p05-incubacion y proceso-spec021-uat-hatchery-s1
DEC06_MUTATIONS = 13 de 13 muertas: backend M1..M7 (quitar RR-42 del alta, RR-42 después del saldo BR-04, quitar RR-42 del PUT, PUT retroactivo, la función pura nunca rechaza, RR-42 aplicada también al egg_dispatch, omitir la tenencia de la granja destino en verificar_ubicacion) y frontend F1..F6 (la función siempre null, sin uso en el envío, aplicada a cualquier tipo, sin asterisco, id nulo en vez de idDeclarado, texto español distinto); M4 (PUT retroactivo) SOBREVIVIÓ en su forma literal y murió con dec06_07b —PUT con destination_farm_id nulo explícito sobre un histórico sin destino—; detalle en B2-mutaciones.md
DEC06_POST_MUTATION_REGRESSION = PASS: backend 2488 passed, 60 skipped en 39m09 (S22); frontend 145 archivos, 965 passed + 1 skipped, tsc -b rc=0, vite build OK (S23); E2E spec024 4 passed, spec023 5, p05 8, spec021 9, p02 9, p04 9, p10 5, p18b 5, proceso-02 7 passed (S24)
```

**Observaciones (no bloquean lo implementado).**

- **`RR-42` no es la tenencia.** La granja destino ajena o inexistente responde `BR-07` por `verificar_ubicacion` (`tenancy.py`), como cualquier otra ubicación del evento; `RR-42` solo dice que el despacho de pollitos **no puede nacer sin granja destino**. La mutación `M7` se aplicó sobre esa verificación preexistente para demostrar que `RR-42` no la sustituye.
- **La no retroactividad se demuestra con `dec06_07b`.** El `PUT` de un histórico sin destino se acepta aunque el cuerpo reenvíe `destination_farm_id: null` explícito; la regla solo mira la granja que el despacho **ya declaraba**. La primera forma de la mutación `M4` sobrevivía porque `dec06_07` no manda la clave; se añadió `dec06_07b` y murió.
- **`ChickBatch` no cambia.** La trazabilidad de pollitos se sigue creando cuando existe recepción de aves en la granja destino (`dec06_09`); el emparejamiento despacho↔recepción por granja destino no se tocó.
- **Lección de las pruebas existentes.** El despacho de pollitos sin destino lo daban por válido **6 archivos de pruebas de backend y 2 E2E**; todos se adaptaron con una **granja destino propia por despacho** (nunca la granja sembrada compartida), lo que además evita acoplar el emparejamiento despacho↔recepción. Ninguna aserción se debilitó.

**Pendientes del cliente (no bloquean lo implementado).**

- Si hay **ventas a terceros** de pollitos: eso abre la **fase 2 de DEC-06** (destinatario externo y su catálogo —empresa, nombre, identificación fiscal opcional, activo/inactivo; sin contactos, precios ni documentos; referenciado solo por el despacho—), que se especifica aparte con su propia migración.
- El **tope de transferencia** de DEC-04 y el **contrato del `KNOWN_ZERO`**/alternativa B de DEC-09, que dependen de datos del cliente.
- Siguen `PENDING`: la alternativa C y **DEC-02 y DEC-14**, que continúan en sus fases **C y D**. *(DEC-02 fase 1 se ratificó e implementó ese mismo 25-12-2026 en `7158d26`; véase la sección siguiente.)*

## Fase C — DEC-02 fase 1 (corrección de cantidades de huevos de una recolección no aprobada)

```text
PHASE_C = COMPLETADA en su fase 1 el 25-12-2026 (sin migración)
IMPLEMENTATION_SHA_C = 7158d26  (7158d26b849c55aaead95c035593d7f8b79f0ef3; rama develop; SIN migración; aún sin push al cerrar este texto)
NEW_MIGRATIONS_C = 0  (egg_movements y CorrectionLog ya existían; no se abre ninguna columna ni tabla)
RULE_CODES_DEC02 = RR-43 (nuevo): «La corrección de la cantidad de huevos solo se admite en la recolección de huevos» · BR-02 (preexistente): saldo de huevos imposible
HARNESS_GUARDS = cabeza Alembic k6f7a8b9c0d1 (sin cambio) · rutas 244 (sin cambio) · tablas 65 (sin cambio)
PENDING_AFTER_C = fase 2 de DEC-02 (reverso con compensación para eventos aprobados, cadena despacho→recepción→carga y copias de cantidad de los lotes de trazabilidad de huevos) · DEC-14 · fase 2 de DEC-06 (destinatario externo) · tope de transferencia (no ratificado ni implementado) · alternativa C · KNOWN_ZERO/alternativa B de DEC-09
```

**Hecho ratificado (25-12-2026, instrucción en la sesión de la responsable técnica: la opción recomendada de la ficha).** La propietaria, a través de la responsable técnica, ratificó **DEC-02 fase 1 tal como constaba en la ficha**, con el **levantamiento expreso de `GA-REM-005` (cantidades inmutables) y `OD-19 §18` (huevos/incubación `BLOCKED_BY_R-161`) SOLO para la cantidad de las filas de la recolección de huevos no aprobada**. El levantamiento es **acotado**: `GA-REM-005` / `OD-19 §18` siguen vigentes para todo lo demás (despacho, recepción en incubadora, clasificación, carga…), que se rige por `RR-43`. Con esta ratificación quedan ratificadas **DEC-12, la parte común de DEC-09, DEC-04, DEC-08, DEC-13, DEC-11, DEC-10, DEC-06 (fase 1) y DEC-02 (fase 1)**.

**Implementado en `7158d26` (`develop`, sin migración).**

- `backend/app/corrections/service.py`: `_corregir_submovimiento` admite `egg_movements[<id>].quantity` (con `_filas_de` como único punto de resolución de las tres tablas corregibles y `SUBMOV_CORREGIBLES["egg_movements"] = {"quantity"}`), la guarda **`RR-43`** en la rama de submovimientos, el bloque **`BR-02`** de saldo fértil y la enumeración de `campos_corregibles_de_evento`, que ofrece filas de huevos **solo** cuando el evento es `egg_collection`.
- Frontend: `frontend/src/utils/correctionFields.ts` (el patrón de submovimiento admite `egg_movements[<id>].<campo>` y la etiqueta de fila es el **tipo de huevo**), `frontend/src/pages/review/CorrectionForm.tsx` (rótulo «Cantidad de huevos · fila N (Fértil)» y cantidad vacía que no se envía) y `frontend/public/locales/{es,en}/translation.json` (`corrections.fields.egg_movements.quantity` y `corrections.eggType`).
- **Alcance exacto ratificado e implementado:** se corrige **solo** `egg_movements[<id>].quantity`, y **solo** en eventos `egg_collection` que estén en un **estado corregible** (`registered`, `pending_review`, `in_review`, `returned`, `rejected`); los eventos **aprobados y siguientes siguen rechazados** por la guarda de estado preexistente (`ESTADOS_CORREGIBLES`); el **original es inmutable** en el `CorrectionLog` con **valor anterior y valor nuevo**, **tipo** (`RR-27`) y **motivo** obligatorios, deja **entrada de auditoría** y **abre una revisión nueva** (el evento pasa a `corrected` y vuelve al ciclo de revisión; la corrección la hace un usuario con permiso **`corrections:correct`** y la aprueba **otro** usuario con permiso de revisión); el **saldo se recalcula** (`get_egg_balance` ya incluye la fila; lo que se descuenta es la bajada); **`BR-02`** rechaza el saldo imposible y se evalúa **solo sobre filas fértiles** (una fila sucia no es disponibilidad, `GA-REM-005-F`), entendiendo la «operación posterior dependiente» de la ficha como **un despacho que consume ese huevo fértil**; **`RR-43`** se evalúa **por tipo de evento antes de la existencia de la fila** y rechaza la corrección de la cantidad de huevos en despacho, recepción en incubadora, clasificación, carga y cualquier otro tipo; **solo `quantity`** (el **tipo de huevo no se corrige**, `dec02_11`); **aislamiento por empresa** (`404` para lo ajeno, `dec02_14`) y **permiso** (`403` sin `corrections:correct`, `dec02_15`).
- **Decisión sobre las copias de cantidad en los lotes de trazabilidad (`EggBatch`):** **no aplica en la fase 1**, porque los lotes de trazabilidad de huevos **nacen del despacho y de la recepción**, que quedan **fuera** por `RR-43`; su tratamiento (junto con el reverso con compensación de los eventos aprobados y la cadena despacho→recepción→carga) queda **para la fase 2 de DEC-02**. Sin migración: cabeza Alembic `k6f7a8b9c0d1`, rutas 244, tablas 65.

**Pruebas.**

```text
DEC02_BACKEND_TARGETED = PASS  (backend/tests/test_c_dec02_egg_quantity_correction.py: 20 casos — dec02_01..dec02_20)
DEC02_FRONTEND_TARGETED = PASS  (frontend/src/pages/review/__tests__/c.dec02.eggQuantityCorrection.test.tsx: 7 casos + 1 caso nuevo en frontend/src/utils/__tests__/correctionFields.test.ts)
DEC02_E2E_TARGETED = PASS  (e2e/spec025-dec02-correccion-huevos.spec.ts: 4 casos — E2E-DEC02-01..04)
DEC02_MUTATIONS = 15 de 16 muertas: backend M1..M11 (quitar RR-43, sin BR-02, BR-02 en filas no fértiles, BR-02 también al subir, off-by-one del umbral, selector de filas de huevos para cualquier evento, campos admitidos sin saltar egg_movements, egg_type corregible, RR-43 evaluada después de buscar la fila, valor original no guardado, fila no escrita) y frontend F1..F5; M4 (BR-02 también al subir) sobrevive como mutante EQUIVALENTE —al subir la bajada es negativa y saldo − bajada nunca es < 0, así que la condición valor < previo es redundante con la fórmula y no requiere test— y F4/F5 sobrevivieron en vitest (mockea react-i18next) y quedaron KILLED en el E2E spec025 caso E2E-DEC02-04 contra los locales reales; detalle en C-mutaciones.md (evidencias C-mutaciones-backend.log y C-mutaciones-frontend.log)
DEC02_REGRESSION_PRE_MUTATION = PASS: backend 2508 passed, 60 skipped en 39m21 (S25-regresion-completa-c-dec02.log), corrida completa ANTES de mutar; frontend 146 archivos / 972 passed + 1 skipped, tsc rc=0, vite build OK (S26-frontend-completo-c-dec02.log)
DEC02_POST_MUTATION_REGRESSION = PASS: backend 2508 passed, 60 skipped en 38m18 (S27-regresion-postmutacion-c-dec02-backend.log); frontend 146 archivos / 972 passed + 1 skipped, tsc rc=0, vite build OK (S28-frontend-postmutacion-c-dec02.log); E2E todos RC=0 (S29-e2e-postmutacion-c-dec02.log): spec025 4, proceso-03 7, p18a 3, spec020 correcciones 4, spec023 5, spec024 4, spec020c (O-23) 2, spec020b (decisiones) 8
DEC02_LOG_SECRETS_SCAN = 0 coincidencias  (escaneo de secretos sobre los registros de esta fase)
```

**Observaciones (no bloquean lo implementado).**

- **`RR-43` es de tipo de evento, no de fila.** Se evalúa antes de buscar la fila (`dec02_20`): un `egg_movements[<id>].quantity` sobre un despacho responde `RR-43` aunque el id no exista, de modo que la regla no se convierte en un oráculo de existencia de filas.
- **`BR-02` solo mira filas fértiles y solo al bajar.** Lo que se descuenta del saldo es la **bajada** (`get_egg_balance` ya incluye la fila); subir no puede dejar el saldo en negativo y por eso la condición `valor < previo` es redundante con la fórmula: es lo que hace **equivalente** al mutante `M4`, que no se cerró con ninguna prueba nueva.
- **F4 y F5 se cerraron donde se ve el recurso real.** Las dos suites de vitest sustituyen `react-i18next` por un mock con su propio diccionario, así que las mutaciones de texto del recurso español sobreviven allí por construcción; el E2E `spec025` (`E2E-DEC02-04`) carga `/locales/es/translation.json` real y las mata. Ninguna prueba se relajó.
- **El estado sigue siendo la guarda de la fase 1.** Aprobar, rechazar o revertir un evento aprobado no cambia: la corrección solo entra en estados corregibles y los aprobados y siguientes siguen rechazados; el reverso con compensación es materia de la fase 2.

**Pendientes del cliente (no bloquean lo implementado).**

- La **fase 2 de DEC-02**: reverso con **compensación** para eventos aprobados, la cadena **despacho→recepción→carga** como operación posterior dependiente y el tratamiento de las **copias de cantidad de los lotes de trazabilidad (`EggBatch`)**, que se especifica aparte.
- La **confirmación por el cliente** del **umbral de aprobación** y de las **correcciones reales** que se hacen hoy en el proceso: la precondición de la ficha (levantar `GA-REM-005` / `OD-19 §18`) **se dio por cubierta** con la instrucción de la responsable técnica del 25-12-2026, y esa confirmación no bloquea lo implementado.
- Siguen `PENDING`: **DEC-14** (modelo definitivo de catálogos), la **fase 2 de DEC-06** (destinatario externo, pendiente de que el cliente confirme ventas a terceros), la parte `KNOWN_ZERO`/alternativa B de DEC-09, el **tope de transferencia** de DEC-04 y la alternativa C.

## Seguridad

```text
SEC04_01_CLASSIFICATION = ALTA en integridad y disponibilidad entre empresas; BAJA en confidencialidad
GLOBAL_OR_TENANT_CATALOG = GLOBAL por diseño documentado (contradicho en la misma tabla de clasificación); hasta la contención el código de escritura los trataba como de empresa, y desde C-1 escritura solo para la autoridad global
CROSS_TENANT_READ = PERMITIDA por diseño (catálogo compartido); solo viaja el id de la línea genética; sin datos sensibles
CROSS_TENANT_WRITE = EXPLOTABLE y demostrada antes de la contención (alta 201, edición 200, baja 204 en breeds y productive-phases; raza colgada de la línea de otra empresa 201)
SECURITY_CONTAINMENT = C-1/C-2 APLICADAS el 22-12-2026 con autorización expresa de la propietaria (commit c5685c7): `_CATALOGOS_SOLO_AUTORIDAD_GLOBAL` {breeds, productive_phases} + `_exigir_autoridad_global()` (403 en alta, edición y baja si el actor no es autoridad global, antes de resolver la fila) + `_verificar_linea_genetica` para razas vía `verificar_catalogo_de_empresa`; la autoridad global sin empresa solo admite líneas de plataforma (OD-14.d)
SEC04_01 = CONTAINED (C-1/C-2/C-3 aplicadas y seguimiento de frontend aplicado; DEC-14 pendiente)
SEC04_01_C3 = APLICADA el 22-12-2026 (commit ab05da2): backend/app/lots/service.py valida la raza (breed_id) del lote al crear y al cambiarla; 400 BR-07 «Raza no encontrado» / «Raza inactiva»; sin regla de dominio nueva
FRONTEND_FOLLOWUP = APLICADO el 22-12-2026 (commit 9215a09): MasterListPage muestra breeds y productive-phases de solo lectura a quien no es SuperAdmin (sin Nuevo/Editar/Desactivar/Reactivar) y con aviso i18n es/en; el backend sigue siendo la fuente de verdad (403)
CROSS_TENANT_READ_AFTER_CONTAINMENT = SIN CAMBIOS (ambas empresas siguen viendo razas y fases)
DEC14_STATUS = PENDING_OWNER_DECISION (el modelo definitivo A/B/C sigue sin ratificar)
```

Consecuencias declaradas de la contención:

- **Funcional.** Un rol de empresa que antes editaba razas o fases ahora recibe `403`. El seguimiento en frontend quedó **APLICADO** el 22-12-2026 (commit `9215a09`): `MasterListPage` muestra `breeds` y `productive-phases` de solo lectura a quien no es SuperAdmin, sin Nuevo/Editar/Desactivar/Reactivar y con un aviso i18n (es/en); la interfaz ya no ofrece la edición que la API rechaza.
- **Alta y edición de lotes (C-3).** Un `breed_id` inexistente responde ahora `400 BR-07` «Raza no encontrado» (antes: `500` por clave foránea) y una raza dada de baja `400 BR-07` «Raza inactiva» (antes se aceptaba). Al cambiar la raza solo se valida si el id es distinto del actual (`OD-21`: reenviar el mismo id, omitir o `null` no valida) y la historia se conserva. El cutover no pasa por esa ruta (usa `Lot(...)` directo y resuelve la raza por nombre).
- **Limitación conocida (OD-14.d), sin cambios.** La autoridad global **sin empresa seleccionada** puede crear razas y fases, pero un `PUT`/`DELETE` le responde `404` por el filtro de inquilino *fail-closed* preexistente; con empresa seleccionada puede todo. Ampliar `_CONTROL_GLOBAL` toca una superficie certificada de OD-14, así que queda como decisión.
- **Sin cambios de esquema.** No hay migraciones ni cambio de esquema; la lectura no cambia.

Resto de maestros: **14 catálogos de empresa aislados** en lectura (lista, búsqueda, detalle) y escritura (alta con `company_id` ajeno, edición y baja por id) con 404 para lo ajeno; filas compartidas de causas de mortalidad y descarte solo de lectura. Máquinas y galpones certificados en la tarea anterior.

## Infraestructura UAT

```text
ROOT_CAUSE = Nginx Proxy Manager sin Proxy Host ni certificado para avicola.globaldv.net (DNS correcto; el proxy responde y no conoce el nombre)
NPM_PROXY_HOST = MISSING
TLS = UNRECOGNIZED_NAME (alerta 112; sin certificado)
BACKEND_CONTAINER = NOT_VERIFIABLE (sin acceso autorizado al servidor)
FRONTEND_CONTAINER = NOT_VERIFIABLE (sin acceso autorizado al servidor)
ADMIN_ACTION_REQUIRED = SI: ORDEN_DE_INTERVENCION_UAT.md (puertos 3005/8002, contenedores y red salen de docker-compose.yml y frontend/nginx.conf)
```

## Runtime

```text
EXPECTED_SHA = el de origin/develop el día de la verificación (cada push a develop reconstruye :dev)
UAT_BACKEND_SHA = UNREACHABLE
UAT_FRONTEND_SHA = UNREACHABLE
DEPLOYMENT_PARITY = NOT_PROVEN
PUBLIC_FUNCTIONAL_VERIFICATION = NOT_RUN (UAT inaccesible)
```

Evidencia pública en `S5-sondeo-publico-uat.txt`: UAT `HTTPS=FAIL`, `CERTIFICATE_HOSTNAME=FAIL`, `UAT_PUBLIC_CHECK=FAIL`; producción (solo lectura) sirve `81ef5c7` y no incluye las correcciones de `develop`, por lo que no sirve para el retest.

## Implementación

```text
PRODUCT_CODE_CHANGED = YES  (backend/app/masters/service.py en c5685c7 · backend/app/lots/service.py en ab05da2 · frontend en 9215a09: frontend/src/pages/masters/MasterListPage.tsx y frontend/public/locales/{es,en}/translation.json · fase B1 en e2b15db: backend/app/operations/{validators.py,service.py} y frontend/src/pages/operations/{transportInspection.ts,TransportInspectionFields.tsx,operationPayload.ts,OperationFormPage.tsx} más frontend/public/locales/{es,en}/translation.json · DEC-04 en d2c4a3c: backend/app/operations/{validators.py,service.py} y frontend/src/pages/operations/{operationPayload.ts,OperationFormPage.tsx} más locales es/en · fase A1 en 1aa2236: backend/app/masters/models.py, backend/alembic/versions/j5e6f7a8b9c0_dec08_dec13_lot_hatchery_plant.py, backend/app/lots/{schemas,service,router}.py, backend/app/operations/{service,validators}.py, backend/app/cutover/service.py y frontend: frontend/src/pages/lots/{LotFormPage.tsx,LotDetailPage.tsx}, frontend/src/pages/operations/{operationPayload.ts,OperationFormPage.tsx}, frontend/src/types/domain.types.ts y locales es/en · fase A2 en ad92aca: backend/app/operations/{models.py,schemas.py,validators.py,service.py,enrichment.py}, backend/alembic/versions/k6f7a8b9c0d1_dec11_dec10_event_destination_hatchery.py y frontend/src/pages/operations/{OperationFormPage.tsx,OperationDetailPage.tsx,operationPayload.ts} más frontend/src/types/domain.types.ts y locales es/en · fase B2 en eda0d01: backend/app/operations/{validators.py,service.py} y frontend/src/pages/operations/{operationPayload.ts,OperationFormPage.tsx} más locales es/en · fase C en 7158d26: backend/app/corrections/service.py y frontend/src/utils/correctionFields.ts, frontend/src/pages/review/CorrectionForm.tsx más locales es/en)
NEW_MIGRATIONS = 2  (fase A1, 1aa2236: backend/alembic/versions/j5e6f7a8b9c0_dec08_dec13_lot_hatchery_plant.py, columna opcional lots.hatchery_id con clave foránea e índice, aditiva y reversible; fase A2, ad92aca: backend/alembic/versions/k6f7a8b9c0d1_dec11_dec10_event_destination_hatchery.py, columna opcional operational_events.destination_hatchery_id con clave foránea e índice, aditiva y sin relleno masivo; la contención, la fase B1, DEC-04, la fase B2 y la fase C no añadieron ninguna)
NEW_DEFECTS_FIXED = 1  (SEC-04-01: aislamiento de escritura de razas y fases, C-1/C-2; C-3 cierra dentro del mismo hallazgo la validación de la raza del lote)
UNAUTHORIZED_DOMAIN_CHANGES = 0  (la contención C-1/C-2 se aplicó con autorización expresa de la propietaria; C-3 no introduce regla de dominio nueva —no cruza raza-línea ni raza-empresa—; DEC-14 sigue sin ratificar; en B1 solo se implementó lo ratificado el 22-12-2026 (DEC-12 y la parte común de DEC-09) y lo ratificado el 23-12-2026 (DEC-04 y, en A1, DEC-08 con DEC-13), lo ratificado el 25-12-2026 (DEC-11 y DEC-10 en A2, DEC-06 fase 1 en B2 y DEC-02 fase 1 en C), y nunca la fase 2 de DEC-06 ni la fase 2 de DEC-02)
```

Además de los cambios de producto en `backend/app/masters/service.py`, `backend/app/lots/service.py` y el frontend (`MasterListPage` y los locales es/en), se agregaron pruebas, documentos y un guion de verificación de solo lectura. Sin migraciones y sin cambio de esquema en la contención ni en la fase B1 (la fase A1 sí añade una migración aditiva: véase abajo).

**Fase A1, DEC-08 y DEC-13 (`1aa2236`, con migración).** Lo implementado es únicamente lo ratificado el 23-12-2026 como solución conjunta: la **planta incubadora** como ubicación operativa del lote de incubadora, con la columna opcional `lots.hatchery_id` (clave foránea a `hatcheries` e índice) creada por la migración aditiva y reversible `j5e6f7a8b9c0` (cabeza Alembic nueva), que además **rellena** la planta solo de los lotes con aperturas de incubadora que apuntan a una única planta y deja nulos los demás; pertenencia por empresa y planta activa, `RR-39`, `RR-38`, el relajo de `BR-08` acotado a `egg_reception_hatchery` y `chick_dispatch` de un lote con planta, el relleno desde la apertura en el cutover y la marca derivada de solo lectura `hatchery_review_required`; **sin granjas ficticias** y **sin reescribir nada**. Detalle en la sección «Fase A1 — DEC-08 y DEC-13 ejecutadas (23-12-2026)». Ninguna otra decisión cambió.

**Fase B1, DEC-04 (`d2c4a3c`, sin migración, sin cambio de esquema).** Lo implementado es únicamente lo ratificado el 23-12-2026: `RR-37` —la carga a incubadora exige incubadora y la transferencia a nacedora exige nacedora de la planta del evento, solo registros nuevos y sin retroactividad, no intercambiables, con la planta derivada de la máquina si el evento no la indica y sin «máquina no identificada»—, con `exigir_maquina_en_las_filas` en `validators.py`, la derivación de `hatchery_id` en el alta de `service.py` y la compuerta del asistente; el tope de transferencia no se tocó. Detalle en la sección «Fase B1 — DEC-04 ejecutada (23-12-2026)». Ninguna otra decisión cambió.

**Fase B1 (`e2b15db`, sin migración, sin cambio de esquema).** Lo implementado es únicamente lo ratificado: un solo validador de la inspección de transporte con sus seis parámetros y rangos (`RR-35`, con componente único en el frontend y compuertas en el asistente) y el rechazo de una recolección de huevos sin ninguna cantidad informada (`RR-36`, servidor y asistente); el cero explícito sigue aceptado, el transporte sigue opcional en salida y despacho (`SPEC 015 D3`), ningún parámetro es obligatorio y no se toca `schemas.py` ni `hatcheryMachines.ts`. El alcance y la evidencia están en la sección «Fase B1 ejecutada».

**Fase C, DEC-02 fase 1 (`7158d26`, sin migración, sin cambio de esquema).** Lo implementado es únicamente lo ratificado el 25-12-2026 con el levantamiento expreso y acotado: la **cantidad** de las filas de huevos de una **recolección no aprobada** se corrige con traza (`RR-43`, «La corrección de la cantidad de huevos solo se admite en la recolección de huevos»), solo `egg_movements[<id>].quantity` y solo en `egg_collection` en estado corregible, con el original inmutable en el `CorrectionLog` (valor anterior y nuevo, tipo y motivo obligatorios, permiso `corrections:correct`, revisión por otro usuario y auditoría), `BR-02` para el saldo fértil imposible y aislamiento por empresa; el tipo de huevo no se corrige y `RR-43` rechaza la corrección de la cantidad de huevos en cualquier otro evento. Detalle en la sección «Fase C — DEC-02 fase 1 (corrección de cantidades de huevos de una recolección no aprobada)». Ninguna otra decisión cambió.

**Fase B2, DEC-06 fase 1 (`eda0d01`, sin migración, sin cambio de esquema).** Lo implementado es únicamente lo ratificado el 25-12-2026: `RR-42` («Indique la granja destino del despacho de pollitos») —el alta de `chick_dispatch` exige `destination_farm_id` de una granja de la empresa, la granja ajena o inexistente sigue siendo `BR-07` (`verificar_ubicacion`, `tenancy.py`), `RR-42` se evalúa antes que el saldo (`BR-04`), y el `PUT` no es retroactivo: los históricos sin destino siguen editables y solo se impide retirar un destino ya declarado—, con `exigir_destino_del_despacho_de_pollitos` en `validators.py`, las dos llamadas en `service.py` (alta y guarda del `PUT`) y la compuerta del asistente (`errorDeDestinoDeDespachoDePollitos`); `ChickBatch`/trazabilidad y el emparejamiento despacho↔recepción no cambian, y la fase 2 (destinatario externo) no se implementa. Detalle en la sección «Fase B2 — DEC-06 fase 1 (despacho de pollitos con granja destino)». Ninguna otra decisión cambió.

## Pruebas

```text
SECURITY_TARGETED = PASS  (SEC-04-01: 23 casos en verde, sin xfail, commit af0a403; matriz de 14 catálogos: 86 passed; mutación M1-M8 sobre masters/service.py: 8/8 KILLED, tras cerrar M5 con una prueba de 403 sobre id inexistente; regresión posterior de 14 archivos de aislamiento y maestros: en verde)
BACKEND_TARGETED = PASS  (las mismas, más C-3: 8 casos nuevos en backend/tests/test_sec04_01_c3_lot_breed_05.py —RED 4 fallos → GREEN 8—, 50 archivos de lotes y aislamiento en verde y mutación M1..M6 6/6 KILLED sobre lots/service.py; evidencia C3-targeted.log y C3-mutaciones.log)
FRONTEND_TARGETED = PASS  (seguimiento 9215a09: prueba nueva de 4 casos en frontend/src/pages/masters/__tests__/sec0401.globalCatalogsReadOnly.test.tsx, RED 2 fallos → GREEN 4; regresión focalizada de maestros y auth 7 archivos / 46 pruebas passed; evidencia F1-frontend-global-readonly.log)
E2E_TARGETED = NOT_RUN
FULL_REGRESSION = PASS  (backend completo con el arnés: 2358 passed, 60 skipped, 0 failed, 0 errores, 34 min 58 s, sobre el commit de implementación c5685c7 más la prueba nueva de af0a403; evidencia S8-regresion-completa-c1c2.log) · tras C-3 (ab05da2, producto idéntico): PASS con el arnés completo — 2366 passed, 60 skipped, 0 failed, 0 errores, 35 min 51 s (= las 2358 previas + las 8 de C-3); evidencia S9-regresion-completa-c3.log · tras B1 (e2b15db): PASS con el arnés completo — 2413 passed, 60 skipped, 0 failed, 0 errores, 45 min 28 s (= las 2366 previas + los 47 nuevos); evidencia S10-regresion-completa-b1.log
FULL_REGRESSION_FRONTEND = PASS  (vitest run completo: 139 archivos / 868 pruebas passed, 0 failed; npx tsc -b y npx vite build limpios —solo avisos preexistentes de Rollup—; evidencia F1-frontend-global-readonly.log) · tras B1 (e2b15db): 140 archivos / 903 pruebas passed + 1 skipped, npx tsc -b rc=0 y npx vite build OK —solo el aviso preexistente de Rollup—; evidencia S11-frontend-completo-b1.log
B1_MUTATIONS = 15 aplicadas (10 backend, 5 frontend) · 14 KILLED · 1 SURVIVED (F-M3) cerrada añadiendo DEC12-26..30 a la suite de frontend; evidencia B1-mutaciones.log
DEC04_BACKEND_TARGETED = PASS  (backend/tests/test_b1_dec04_machine_required.py: 20 casos; 15 en d2c4a3c + DEC04-16/17 tras la mutación)
DEC04_FRONTEND_TARGETED = PASS  (frontend/src/pages/operations/__tests__/b2.dec04.machineRequired.test.tsx: 18 casos; evidencia B2-dec04-frontend-targeted.log)
DEC04_MUTATIONS = 14 aplicadas (8 backend, 6 frontend) · 12 KILLED de inmediato · 2 SURVIVED (B-M6, B-M8) cerradas con DEC04-16 y DEC04-17 · 14/14 KILLED; evidencia B2-mutaciones.log
DEC04_E2E = PASS con arnés local (8099/5199, --workers=1): 38 passed / 0 failed en los 9 specs afectados + 8 passed en los 5 specs que comparten helpers; evidencia B2-dec04-e2e.log; UAT sigue inaccesible (no es E2E de UAT)
DEC08_BACKEND_TARGETED = PASS  (backend/tests/test_a1_dec08_dec13_lot_plant.py: 11 casos; backend/tests/test_a1_dec08_dec13_event_plant.py: 15 casos — 13 en la implementación + dec08_23 y dec08_24 tras las mutaciones supervivientes M4/M5)
DEC08_FRONTEND_TARGETED = PASS  (frontend/src/pages/lots/__tests__/a1.dec08.lotPlant.test.tsx: 10 casos; frontend/src/pages/operations/__tests__/a1.dec08.eventPlant.test.tsx: 11 casos)
DEC08_MUTATIONS = 36/36 muertas: backend 19 sub-mutaciones (17 muertas de inmediato, 2 supervivientes M4/M5 cerradas con dec08_23/dec08_24, más M14c y M15 ejecutadas después) y frontend 17/17; evidencias B3-mutaciones-backend.log y B3-mutaciones-frontend.log
DEC08_FULL_REGRESSION = PASS  (backend POSTERIOR a las mutaciones: 2459 passed, 60 skipped, 0 failed, 33 min 20 s; antes 2428; evidencia S16-regresion-postmutacion-dec08.log. Primera corrida 2455 passed / 2 failed —test_areas y el X-04—, ambos corregidos solo en pruebas: S14-regresion-completa-dec08.log)
DEC08_FULL_REGRESSION_FRONTEND = PASS  (vitest run completo: 143 archivos, 942 passed + 1 skipped, antes 921; npx tsc -b rc=0; npx vite build OK; evidencia S15-frontend-completo-dec08.log)
DEC08_E2E = PASS con arnés local: 11 specs, 59 passed, 0 failed (spec022 5 casos); ningún spec existente necesitó adaptación; 22 archivos históricos de evidencia regenerados y restaurados con git restore antes de commitear; evidencia B3-dec08-e2e.log; UAT sigue inaccesible (no es E2E de UAT)
DEC11_DEC10_BACKEND_TARGETED = PASS  (backend/tests/test_a2_dec11_dec10_egg_dispatch.py: 18 casos)
DEC11_DEC10_FRONTEND_TARGETED = PASS  (frontend/src/pages/operations/__tests__/a2.dec11.dec10.eggDispatch.test.tsx: 15 casos)
DEC11_DEC10_MUTATIONS = 16 de 16 muertas (backend M1..M8, frontend F1..F8); evidencia A2-mutaciones.md
DEC11_DEC10_POST_MUTATION_REGRESSION = PASS  (backend 2477 passed, S19; frontend 144 archivos, 957 passed + 1 skipped, S20; E2E spec023/p02/p04/p10 verdes, S21)
DEC06_BACKEND_TARGETED = PASS  (backend/tests/test_b2_dec06_chick_dispatch_destination.py: 11 casos — dec06_01..dec06_10 más dec06_07b, añadido tras la mutación M4)
DEC06_FRONTEND_TARGETED = PASS  (frontend/src/pages/operations/__tests__/b2.dec06.chickDispatchDestination.test.tsx: 8 casos)
DEC06_E2E_TARGETED = PASS  (e2e/spec024-dec06-despacho-pollitos.spec.ts: 4 casos)
DEC06_MUTATIONS = 13 de 13 muertas (backend M1..M7, frontend F1..F6); M4 (PUT retroactivo) sobrevivió en su forma literal y murió con dec06_07b; evidencia B2-mutaciones.md
DEC06_POST_MUTATION_REGRESSION = PASS: backend 2488 passed, 60 skipped en 39m09 (S22); frontend 145 archivos, 965 passed + 1 skipped, tsc -b rc=0, vite build OK (S23); E2E spec024 4 passed, spec023 5, p05 8, spec021 9, p02 9, p04 9, p10 5, p18b 5, proceso-02 7 passed (S24)
```

## Estado final

```text
BREEDER_PRODUCTION_S1 = PARTIAL
HATCHERY_S2 = PARTIAL
SEC04_01 = CONTAINED (C-1/C-2/C-3 aplicadas y seguimiento de frontend aplicado, DEC-14 pendiente)
PHASE_B1 = COMPLETADA salvo el KNOWN_ZERO de DEC-09 (DEC-12 y parte común de DEC-09 COMPLETAS e implementadas en e2b15db; DEC-04 COMPLETA e implementada en d2c4a3c, RR-37; KNOWN_ZERO, alternativa B y tope de transferencia pendientes)
PHASE_A1 = COMPLETADA el 23-12-2026 (DEC-08 y DEC-13 ratificadas e implementadas en 1aa2236, RR-38 y RR-39, con la migración aditiva j5e6f7a8b9c0 y cabeza Alembic nueva)
PHASE_A2 = COMPLETADA el 25-12-2026 (DEC-11 y DEC-10 ratificadas e implementadas en ad92aca, RR-40 y RR-41, con la migración aditiva k6f7a8b9c0d1 y cabeza Alembic nueva sobre j5e6f7a8b9c0; rutas 244 y tablas 65 sin cambio; aún sin push al cerrar este texto)
PHASE_B2 = COMPLETADA en su fase 1 el 25-12-2026 (DEC-06 fase 1 ratificada e implementada en eda0d01, RR-42, SIN migración: la cabeza Alembic sigue en k6f7a8b9c0d1, rutas 244 y tablas 65 sin cambio; la fase 2 —destinatario externo y catálogo de externos— queda PENDING, dependiente de que el cliente confirme ventas a terceros; aún sin push al cerrar este texto)
PHASE_C = COMPLETADA en su fase 1 el 25-12-2026 (DEC-02 fase 1 ratificada e implementada en 7158d26, RR-43, SIN migración: la cantidad de las filas de huevos de una recolección no aprobada se corrige con traza, con levantamiento expreso de GA-REM-005 y OD-19 §18 solo para ese alcance; la cabeza Alembic sigue en k6f7a8b9c0d1, rutas 244 y tablas 65 sin cambio; la fase 2 —reverso/compensación de eventos aprobados, cadena despacho→recepción→carga y copias de cantidad de los lotes de trazabilidad EggBatch— queda PENDING; aún sin push al cerrar este texto)
DOMAIN_DECISIONS_RATIFIED = DEC-12 y parte común de DEC-09 (22-12-2026, implementadas en e2b15db), DEC-04, DEC-08 y DEC-13 (23-12-2026, implementadas en d2c4a3c y 1aa2236), DEC-11 y DEC-10 (25-12-2026, implementadas en ad92aca), DEC-06 fase 1 (25-12-2026, implementada en eda0d01) y DEC-02 fase 1 (25-12-2026, implementada en 7158d26)
DOMAIN_DECISIONS_PENDING = DEC-14, la FASE 2 de DEC-02 (reverso/compensación de eventos aprobados, cadena despacho→recepción→carga y copias de cantidad de los lotes de trazabilidad EggBatch) y la FASE 2 de DEC-06 (destinatario externo y catálogo de externos), más la parte KNOWN_ZERO (con la alternativa B, «al menos una cantidad > 0») de DEC-09; más DEC-03, DEC-05, el tope de transferencia de la sesión 1 y la alternativa C
UAT_INFRASTRUCTURE = FAILED
DEPLOYMENT_PARITY = NOT_PROVEN

TECHNICAL_RETEST_READY = NO
FULL_FUNCTIONAL_RETEST_READY = NO

DEVELOP_READY_FOR_PR = NO
OWNER_UAT_READY = NO
OWNER_ACCEPTED = NO

PR_CREATED = NO
MAIN_CHANGED = NO
PRODUCTION_DEPLOYED = NO
```

Pendiente tras la contención, B1, A1, A2, B2 y C (fase 1): (1) ratificar DEC-14 (modelo definitivo A, B o C) y, con él, el cierre de `SEC04_01`; (2) ratificar las decisiones de dominio que siguen `PENDING` —la **fase 2 de DEC-02** (reverso/compensación de eventos aprobados, cadena despacho→recepción→carga y copias de cantidad de los lotes de trazabilidad `EggBatch`), la **fase 2 de DEC-06** (destinatario externo y catálogo de externos, que depende de que el cliente confirme ventas a terceros), la **parte `KNOWN_ZERO` de DEC-09** (con la alternativa B, «al menos una cantidad > 0») y el **tope de transferencia** de DEC-04—; DEC-12 y la **parte común de DEC-09** quedaron **ratificadas** el 22-12-2026 e **implementadas** en `e2b15db`, **DEC-04** quedó **ratificada** el 23-12-2026 e **implementada** en `d2c4a3c` (`RR-37`), **DEC-08 con DEC-13** quedaron **ratificadas** el 23-12-2026 e **implementadas** en `1aa2236` (`RR-38`, `RR-39`, migración `j5e6f7a8b9c0`), con lo que la **fase A1 queda COMPLETADA**, **DEC-11 y DEC-10** quedaron **ratificadas** el 25-12-2026 e **implementadas** en `ad92aca` (`RR-40`, `RR-41`, migración `k6f7a8b9c0d1`), con lo que la **fase A2 queda COMPLETADA**, **DEC-06 fase 1** quedó **ratificada** el 25-12-2026 e **implementada** en `eda0d01` (`RR-42`, sin migración), con lo que la **fase B2 queda COMPLETADA en su fase 1**, y **DEC-02 fase 1** quedó **ratificada** el 25-12-2026 e **implementada** en `7158d26` (`RR-43`, sin migración, con el levantamiento expreso de `GA-REM-005` / `OD-19 §18` solo para la cantidad de las filas de la recolección de huevos no aprobada), con lo que la **fase C queda COMPLETADA en su fase 1**; (3) la limitación OD-14.d (ampliar `_CONTROL_GLOBAL` toca una superficie certificada de OD-14); (4) la recuperación de UAT y el retest (UAT sigue caído: no hay paridad ni retest). El seguimiento de frontend (`9215a09`) y la contención menor C-3 (`ab05da2`) quedaron **aplicados** el 22-12-2026, la fase B1 (`e2b15db`) **implementada** el 22-12-2026 y la fase A1 (`1aa2236`) **implementada** el 23-12-2026; la regresión completa del backend tras C-3 **pasó** (PASS: 2366 passed, 60 skipped, 0 failed, 0 errores, 35 min 51 s, sobre `ab05da2` con producto idéntico; evidencia `S9-regresion-completa-c3.log`), la posterior a B1 **pasó** (PASS: 2413 passed, 60 skipped, 0 failed, 0 errores, 45 min 28 s; evidencia `S10-regresion-completa-b1.log`), la posterior a DEC-04 **pasó** (PASS: 2428 passed, 60 skipped, 0 failed, 35 min 52 s; evidencia `S12-regresion-completa-dec04.log`) y la posterior a las mutaciones de A1 **pasó** (PASS: 2459 passed, 60 skipped, 0 failed, 33 min 20 s; evidencia `S16-regresion-postmutacion-dec08.log`), con el frontend completo en 903 passed + 1 skipped tras B1 (`S11-frontend-completo-b1.log`), 921 passed + 1 skipped tras DEC-04 (`S13-frontend-completo-dec04.log`) y 942 passed + 1 skipped tras A1 (`S15-frontend-completo-dec08.log`). `FINAL_SHA` se registra en el chat.

## Acciones, responsables y compuertas

| # | Acción | Responsable | Compuerta que desbloquea |
|---|---|---|---|
| 1 | Crear Proxy Host y certificado de `avicola.globaldv.net`; verificar contenedores e imágenes (`ORDEN_DE_INTERVENCION_UAT.md`) | Administrador del servidor | Paridad, retest técnico, rotación `qa.*` |
| 2 | ~~Autorizar o no la contención C-1/C-2 de razas y fases~~ — **AUTORIZADA y APLICADA** el 22-12-2026 (`c5685c7`, pruebas `af0a403`) | Propietaria | `SEC04_01 = CONTAINED` ✅ |
| 2-bis | ~~Confirmar el alcance y ejecutar el seguimiento en frontend (ocultar/desactivar la edición de razas y fases para roles de empresa)~~ — **APLICADO** el 22-12-2026 (`9215a09`): `MasterListPage` muestra `breeds` y `productive-phases` de solo lectura a quien no es SuperAdmin, sin Nuevo/Editar/Desactivar/Reactivar y con aviso i18n es/en; 4 casos nuevos (RED 2 → GREEN 4), frontend completo 139 archivos / 868 pruebas | Propietaria + equipo técnico | Interfaz coherente con la contención ✅ |
| 2-ter | ~~Contención menor C-3 (validar `breed_id` al crear un lote y al cambiar la raza)~~ — **APLICADA** el 22-12-2026 (`ab05da2`): `400 BR-07` «Raza no encontrado» / «Raza inactiva»; 8 casos nuevos, 50 archivos de lotes/aislamiento en verde, mutación 6/6 KILLED | Equipo técnico | Integridad de la referencia de raza en lotes ✅ (regresión completa tras C-3 **PASS**: 2366 passed, 60 skipped, 0 failed, 35 min 51 s; `S9-regresion-completa-c3.log`) |
| 2-quater | Limitación OD-14.d: la autoridad global **sin empresa seleccionada** crea razas y fases pero un `PUT`/`DELETE` le da `404` por el filtro *fail-closed*; ampliar `_CONTROL_GLOBAL` toca una superficie certificada de OD-14 | Propietaria + equipo técnico (decisión de dominio) | Superficie completa de catálogos globales |
| 3 | Responder DEC-14 (¿razas propias por empresa?) y las consultas de la sección 7 de `DEC14_…` | Propietaria + administrador | Modelo definitivo de catálogos |
| 4 | ~~Ratificar DEC-12 y la parte común de DEC-09~~ — **RATIFICADAS el 22-12-2026** por mensaje en la sesión (a través de la responsable técnica) e **IMPLEMENTADAS** en `e2b15db` (`RR-35`/`RR-36`, sin migración; backend 47 casos + frontend 36, mutaciones 15/15 muertas, regresión completa 2413 passed) | Propietaria + equipo técnico | Fase B1 parcial ✅ |
| 4-ter | ~~Ratificar DEC-04 (máquina obligatoria en carga y transferencia)~~ — **RATIFICADA el 23-12-2026** por mensaje en la sesión («ratifico», a través de la responsable técnica) e **IMPLEMENTADA** en `d2c4a3c` (`RR-37`, sin migración; backend 20 casos + frontend 18, mutaciones 14/14 muertas, E2E de arnés 38 passed, regresión completa 2428 passed) | Propietaria + equipo técnico | Fase B1 COMPLETADA salvo el `KNOWN_ZERO` de DEC-09 ✅ |
| 4-quater | ~~Ratificar DEC-08 y DEC-13 (la planta incubadora como ubicación operativa del lote de incubadora, solución conjunta)~~ — **RATIFICADAS el 23-12-2026** por mensaje en la sesión («si ratifico», a través de la responsable técnica) e **IMPLEMENTADAS** en `1aa2236` (`RR-38`, `RR-39`, migración aditiva `j5e6f7a8b9c0`; backend 11 + 15 casos, frontend 10 + 11, mutaciones 36/36 muertas, E2E 59 passed, regresión completa 2459 passed y frontend 942 passed) | Propietaria + equipo técnico | Fase A1 COMPLETADA ✅ |
| 4-quinquies | ~~Ratificar DEC-06 fase 1 (el despacho de pollitos declara su granja destino propia)~~ — **RATIFICADA el 25-12-2026** por instrucción de la responsable técnica (la opción recomendada de la ficha) e **IMPLEMENTADA** en `eda0d01` (`RR-42`, **sin migración**; backend 11 casos + frontend 8 + E2E 4, mutaciones 13/13 muertas, regresión posterior a las mutaciones en `S22`/`S23`/`S24`: «PASS: backend 2488 passed, 60 skipped en 39m09 (S22); frontend 145 archivos, 965 passed + 1 skipped, tsc -b rc=0, vite build OK (S23); E2E spec024 4 passed, spec023 5, p05 8, spec021 9, p02 9, p04 9, p10 5, p18b 5, proceso-02 7 passed (S24)») | Propietaria + equipo técnico | Fase B2 COMPLETADA en su fase 1 ✅ |
| 4-bis | Ratificar, modificar o rechazar lo que sigue `PENDING`: **DEC-14**, la **fase 2 de DEC-02** (DEC-11 y DEC-10: RATIFIED 25-12-2026 / IMPLEMENTADA `ad92aca`; **DEC-06**: RATIFIED 25-12-2026 en su **fase 1** / IMPLEMENTADA `eda0d01`, y su **fase 2** —destinatario externo y catálogo de externos— sigue PENDING a la espera de que el cliente confirme ventas a terceros; **DEC-02**: RATIFIED 25-12-2026 en su **fase 1** / IMPLEMENTADA `7158d26`, y su **fase 2** —reverso/compensación de eventos aprobados, cadena despacho→recepción→carga y copias de cantidad de los lotes de trazabilidad `EggBatch`— sigue PENDING), la **parte `KNOWN_ZERO` de DEC-09** (con la alternativa B, «al menos una cantidad > 0») y el **tope de transferencia** de DEC-04 (la ejecución de C-1/C-2/C-3, del seguimiento de frontend, de B1, de DEC-04, de A1, de A2, de B2 y de C no las ratifica) | Propietaria | Una SPEC por fase (`FASES_DE_IMPLEMENTACION.md`) |
| 5 | Confirmar hechos de proceso (**máquinas cargadas en el maestro de todas las plantas** —una planta sin máquinas no podrá registrar cargas desde DEC-04—, eventual **excepción «máquina no identificada»** con su justificación —hoy no existe—, **si un lote puede cambiar de planta o repartirse entre plantas**, **consulta a la base real de lotes de incubadora manuales que usan una granja que «representa» la planta**, jornadas con producción cero, destinos externos, «centro de clasificación», **lista de parámetros de inspección que deberían ser obligatorios —hoy ninguno lo es—** y la **unidad de `transport_density` en el despacho de huevos**) | Yolinel / Maira | Condiciones previas de las fases; las de máquinas, «máquina no identificada», parámetros, `transport_density` y las de A1 (cambio o reparto de planta del lote y consulta a la base real) no bloquean lo ya implementado en B1 y A1 |
| 6 | Tras UAT: paridad, pruebas de navegador dirigidas de las dos correcciones (peso negativo, máquinas por planta), confirmar vigencia de `qa.*` y rotar solo si sigue vigente | Equipo técnico | `TECHNICAL_RETEST_READY` |

**Punto 4-bis, explícito.** Tras las ratificaciones del 22-12-2026, del **23-12-2026** y del **25-12-2026** quedan `PENDING`: **DEC-14**, la **fase 2 de DEC-02** (reverso/compensación de eventos aprobados, cadena despacho→recepción→carga y copias de cantidad de los lotes de trazabilidad `EggBatch`), la **fase 2 de DEC-06** (destinatario externo y catálogo de externos, que depende de que el cliente confirme ventas a terceros), más la **parte `KNOWN_ZERO` de DEC-09** (con la alternativa B, «al menos una cantidad > 0») y el **tope de transferencia** de DEC-04 (y la alternativa C). Están ratificadas e implementadas **DEC-12** y la **parte común de DEC-09** (rechazar una recolección sin ninguna cantidad informada), en `e2b15db`; **DEC-04** (incubadora en la carga y nacedora en la transferencia, de la planta del evento, solo registros nuevos, sin retroactividad, no intercambiables, planta derivada de la máquina, sin «máquina no identificada»), en `d2c4a3c` (`RR-37`); **DEC-08 con DEC-13** (la planta incubadora como ubicación operativa del lote de incubadora, columna opcional `lots.hatchery_id` con migración aditiva `j5e6f7a8b9c0`, `RR-38` y `RR-39`, sin granjas ficticias), en `1aa2236`; **DEC-11 con DEC-10** (el despacho de huevos declara su destino y el transporte es obligatorio hacia una planta incubadora, columna opcional `operational_events.destination_hatchery_id` con migración aditiva `k6f7a8b9c0d1`, `RR-40` y `RR-41`), en `ad92aca`; y **DEC-06 fase 1** (el despacho de pollitos declara su granja destino propia, `RR-42`, **sin migración**), en `eda0d01`; y **DEC-02 fase 1** (la cantidad de las filas de huevos de una recolección no aprobada se corrige con traza, `RR-43`, **sin migración**, con el levantamiento expreso de `GA-REM-005` / `OD-19 §18` solo para ese alcance), en `7158d26`. Lo ejecutado antes por contención (seguimiento de frontend `9215a09` y C-3 `ab05da2`) fue lo recomendado que **no** exige ratificación de dominio. Una petición general de «ejecutar lo recomendado» **no equivale a ratificar** ninguna decisión: el mandato exige ratificación expresa de cada una y varias requieren confirmación del cliente (máquinas cargadas, jornadas con producción cero, **ventas a terceros** —que abriría la fase 2 de DEC-06—, «centro de clasificación», parámetros de inspección obligatorios, cambio o reparto de planta de un lote).

## Observaciones

- `TENANT_RESOURCE_CLASSIFICATION.md` clasifica `breeds` como GLOBAL y como «TENANT derivado» a la vez; se corrige cuando DEC-14 se ratifique.
- El comentario de cabecera de `scripts/verify_runtime_sha.sh` dice que las imágenes solo se reconstruyen si el push toca `backend/**` o `frontend/**`; el flujo vigente no tiene filtro de rutas (SPEC 017 D-C3). La lógica de comparación por árboles sigue siendo válida; solo el comentario está desactualizado.
- Observación menor heredada: crear un lote con una granja ajena responde 403 y con una inexistente no, lo que distingue lo ajeno de lo inexistente.
- `qa.*`: no se rotó ninguna credencial (UAT inaccesible y la vigencia de la autorización del 14-12-2026 no se pudo confirmar).
