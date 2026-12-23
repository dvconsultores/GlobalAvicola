# TASK CLOSURE REPORT — GA-OWNER-DOMAIN-DECISIONS-SEC04-UAT-ENABLEMENT-05

**Fecha:** 22-12-2026 · **Proyecto:** Global Avícola · **Resultado:** documentación y seguridad de pruebas completas; **la contención SEC-04-01 C-1/C-2 fue autorizada por la propietaria y quedó aplicada en `develop`**; el 22-12-2026 se aplicaron además, a petición de la propietaria, lo recomendado que no requiere ratificación de dominio: el **seguimiento de frontend** (`9215a09`) y la **contención menor C-3** (`ab05da2`); y ese mismo día la propietaria **ratificó DEC-12 y la parte común de DEC-09**, que quedaron **implementadas en `develop`** (`e2b15db`, fase B1, sin migración); el **23-12-2026 ratificó DEC-04** («ratifico», por mensaje en la sesión), **implementada en `develop`** en `d2c4a3c` (`RR-37`, sin migración), con lo que la fase B1 queda **COMPLETADA salvo el `KNOWN_ZERO` de DEC-09**. El resto de las decisiones de dominio (DEC-02, 06, 08, 10, 11, 13, DEC-14, la parte `KNOWN_ZERO`/alternativa B de DEC-09 y el tope de transferencia) y la recuperación de UAT quedan pendientes de personas externas a esta sesión.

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
FINAL_SHA = véase el informe de la conversación (un archivo no puede contener su propio SHA)
REMOTE_DEVELOP_SHA / REMOTE_SHA_MATCH = véase el informe de la conversación
MAIN_SHA = 81ef5c795c34d8bea9ea568bed1134c026f66842  (sin cambios)
```

## Decisiones (DEC-12 y la parte común de DEC-09 ratificadas e implementadas el 22-12-2026, y DEC-04 el 23-12-2026; las demás, pendientes)

Hallazgo previo: **ninguna de las nueve queda resuelta por un contrato ya aprobado** (`FICHAS_CONSOLIDADAS_V2.md` §1). Detalle por fila en `MATRIZ_APROBACION_V2.csv`.

```text
DEC02: RECOMMENDATION = fase 1 correcciones gobernadas de huevos no aprobados · APPROVED_CONTRACT = NONE (choca con GA-REM-005 y OD-19 §18) · CLIENT_CONFIRMATION_REQUIRED = SI · OWNER_RATIFICATION = PENDING · IMPLEMENTATION_READY = NO
DEC04: RECOMMENDATION = incubadora en carga / nacedora en transferencia, de la planta del evento, solo nuevos · APPROVED_CONTRACT = NONE (SPEC 021 B5 solo diseño) · CLIENT_CONFIRMATION_REQUIRED = SI (máquinas cargadas en el maestro de todas las plantas; eventual excepción «máquina no identificada», hoy inexistente) · OWNER_RATIFICATION = RATIFIED 23-12-2026 · IMPLEMENTATION_READY = YES · IMPLEMENTED en d2c4a3c (RR-37); el TOPE DE TRANSFERENCIA sigue PENDING (no ratificado ni implementado)
DEC06: RECOMMENDATION = destino por tipo: granja propia (fase 1) o externo catalogado (fase 2) · APPROVED_CONTRACT = PARTIAL_ADJACENT (OD-10.b entre unidades) · CLIENT_CONFIRMATION_REQUIRED = SI · PENDING · NO
DEC08: RECOMMENDATION = planta como ubicación del lote de incubadora (columna opcional) · APPROVED_CONTRACT = NONE · SI · PENDING · NO
DEC09: RECOMMENDATION = UNKNOWN rechazado; KNOWN_ZERO solo si el proceso lo confirma; POSITIVE válida · APPROVED_CONTRACT = NONE (analogías UNKNOWN y RR-29) · SI · OWNER_RATIFICATION = RATIFIED 22-12-2026 SOLO EN LA PARTE COMÚN (rechazar una recolección sin ninguna cantidad informada) e IMPLEMENTED en e2b15db (RR-36) · KNOWN_ZERO y alternativa B («al menos una cantidad > 0»): PENDING y NO implementadas · el cero explícito sigue aceptado
DEC10: RECOMMENDATION = destino por tipo y transporte obligatorio hacia planta incubadora, una sola solución con DEC-11 · APPROVED_CONTRACT = NONE · SI · PENDING · NO
DEC11: RECOMMENDATION = «Planta incubadora destino» con integridad referencial; la entidad destino no es una máquina · APPROVED_CONTRACT = NONE · CLIENT_CONFIRMATION_REQUIRED = NO (consulta a la base real) · PENDING · NO
DEC12: RECOMMENDATION = un validador y un componente; al menos un parámetro válido; obligatoriedad según procedimiento aprobado · APPROVED_CONTRACT = PARTIAL_ADJACENT (SPEC 015 D3, RR-28) · CLIENT_CONFIRMATION_REQUIRED = SI (solo la lista de parámetros que deberían ser obligatorios: hoy ninguno lo es) · OWNER_RATIFICATION = RATIFIED 22-12-2026 · IMPLEMENTATION_READY = YES · IMPLEMENTED en e2b15db (RR-35)
DEC13: RECOMMENDATION = evento nuevo de la planta del lote; si no la indica hereda · APPROVED_CONTRACT = NONE · SI · PENDING · NO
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
PENDING_AFTER_DEC04 = tope de transferencia (no ratificado ni implementado) · alternativa C · DEC-02, DEC-06, DEC-08, DEC-10, DEC-11, DEC-13, DEC-14 · KNOWN_ZERO/alternativa B de DEC-09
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
- Siguen `PENDING`: la alternativa C, DEC-02, 06, 08, 10, 11, 13, 14 y la parte `KNOWN_ZERO`/alternativa B de DEC-09.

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
PRODUCT_CODE_CHANGED = YES  (backend/app/masters/service.py en c5685c7 · backend/app/lots/service.py en ab05da2 · frontend en 9215a09: frontend/src/pages/masters/MasterListPage.tsx y frontend/public/locales/{es,en}/translation.json · fase B1 en e2b15db: backend/app/operations/{validators.py,service.py} y frontend/src/pages/operations/{transportInspection.ts,TransportInspectionFields.tsx,operationPayload.ts,OperationFormPage.tsx} más frontend/public/locales/{es,en}/translation.json · DEC-04 en d2c4a3c: backend/app/operations/{validators.py,service.py} y frontend/src/pages/operations/{operationPayload.ts,OperationFormPage.tsx} más locales es/en)
NEW_MIGRATIONS = 0
NEW_DEFECTS_FIXED = 1  (SEC-04-01: aislamiento de escritura de razas y fases, C-1/C-2; C-3 cierra dentro del mismo hallazgo la validación de la raza del lote)
UNAUTHORIZED_DOMAIN_CHANGES = 0  (la contención C-1/C-2 se aplicó con autorización expresa de la propietaria; C-3 no introduce regla de dominio nueva —no cruza raza-línea ni raza-empresa—; DEC-14 sigue sin ratificar; en B1 solo se implementó lo ratificado el 22-12-2026 (DEC-12 y la parte común de DEC-09) y lo ratificado el 23-12-2026 (DEC-04))
```

Además de los cambios de producto en `backend/app/masters/service.py`, `backend/app/lots/service.py` y el frontend (`MasterListPage` y los locales es/en), se agregaron pruebas, documentos y un guion de verificación de solo lectura. Sin migraciones y sin cambio de esquema.

**Fase B1, DEC-04 (`d2c4a3c`, sin migración, sin cambio de esquema).** Lo implementado es únicamente lo ratificado el 23-12-2026: `RR-37` —la carga a incubadora exige incubadora y la transferencia a nacedora exige nacedora de la planta del evento, solo registros nuevos y sin retroactividad, no intercambiables, con la planta derivada de la máquina si el evento no la indica y sin «máquina no identificada»—, con `exigir_maquina_en_las_filas` en `validators.py`, la derivación de `hatchery_id` en el alta de `service.py` y la compuerta del asistente; el tope de transferencia no se tocó. Detalle en la sección «Fase B1 — DEC-04 ejecutada (23-12-2026)». Ninguna otra decisión cambió.

**Fase B1 (`e2b15db`, sin migración, sin cambio de esquema).** Lo implementado es únicamente lo ratificado: un solo validador de la inspección de transporte con sus seis parámetros y rangos (`RR-35`, con componente único en el frontend y compuertas en el asistente) y el rechazo de una recolección de huevos sin ninguna cantidad informada (`RR-36`, servidor y asistente); el cero explícito sigue aceptado, el transporte sigue opcional en salida y despacho (`SPEC 015 D3`), ningún parámetro es obligatorio y no se toca `schemas.py` ni `hatcheryMachines.ts`. El alcance y la evidencia están en la sección «Fase B1 ejecutada».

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
```

## Estado final

```text
BREEDER_PRODUCTION_S1 = PARTIAL
HATCHERY_S2 = PARTIAL
SEC04_01 = CONTAINED (C-1/C-2/C-3 aplicadas y seguimiento de frontend aplicado, DEC-14 pendiente)
PHASE_B1 = COMPLETADA salvo el KNOWN_ZERO de DEC-09 (DEC-12 y parte común de DEC-09 COMPLETAS e implementadas en e2b15db; DEC-04 COMPLETA e implementada en d2c4a3c, RR-37; KNOWN_ZERO, alternativa B y tope de transferencia pendientes)
DOMAIN_DECISIONS_RATIFIED = DEC-12 y parte común de DEC-09 (22-12-2026, implementadas en e2b15db) y DEC-04 (23-12-2026, implementada en d2c4a3c, RR-37)
DOMAIN_DECISIONS_PENDING = 7 + 1 parte: DEC-02, DEC-06, DEC-08, DEC-10, DEC-11, DEC-13, DEC-14 y la parte KNOWN_ZERO (con la alternativa B, «al menos una cantidad > 0») de DEC-09; más DEC-03, DEC-05, el tope de transferencia de la sesión 1 y la alternativa C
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

Pendiente tras la contención y tras B1: (1) ratificar DEC-14 (modelo definitivo A, B o C) y, con él, el cierre de `SEC04_01`; (2) ratificar las decisiones de dominio que siguen `PENDING` —**DEC-02, DEC-06, DEC-08, DEC-10, DEC-11 y DEC-13**, la **parte `KNOWN_ZERO` de DEC-09** (con la alternativa B, «al menos una cantidad > 0») y el **tope de transferencia** de DEC-04—; DEC-12 y la **parte común de DEC-09** quedaron **ratificadas** el 22-12-2026 e **implementadas** en `e2b15db`, y **DEC-04** quedó **ratificada** el 23-12-2026 e **implementada** en `d2c4a3c` (`RR-37`); (3) la limitación OD-14.d (ampliar `_CONTROL_GLOBAL` toca una superficie certificada de OD-14); (4) la recuperación de UAT y el retest (UAT sigue caído: no hay paridad ni retest). El seguimiento de frontend (`9215a09`) y la contención menor C-3 (`ab05da2`) quedaron **aplicados** el 22-12-2026, y la fase B1 (`e2b15db`) **implementada** el 22-12-2026; la regresión completa del backend tras C-3 **pasó** (PASS: 2366 passed, 60 skipped, 0 failed, 0 errores, 35 min 51 s, sobre `ab05da2` con producto idéntico; evidencia `S9-regresion-completa-c3.log`) la posterior a B1 **pasó** (PASS: 2413 passed, 60 skipped, 0 failed, 0 errores, 45 min 28 s; evidencia `S10-regresion-completa-b1.log`) y la posterior a DEC-04 **pasó** (PASS: 2428 passed, 60 skipped, 0 failed, 35 min 52 s; evidencia `S12-regresion-completa-dec04.log`), con el frontend completo en 903 passed + 1 skipped tras B1 (`S11-frontend-completo-b1.log`) y en 921 passed + 1 skipped tras DEC-04 (`S13-frontend-completo-dec04.log`). `FINAL_SHA` se registra en el chat.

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
| 4-bis | Ratificar, modificar o rechazar lo que sigue `PENDING`: **DEC-02, DEC-06, DEC-08, DEC-10, DEC-11, DEC-13**, la **parte `KNOWN_ZERO` de DEC-09** (con la alternativa B, «al menos una cantidad > 0»), el **tope de transferencia** de DEC-04 y **DEC-14** (la ejecución de C-1/C-2/C-3, del seguimiento de frontend, de B1 y de DEC-04 no las ratifica) | Propietaria | Una SPEC por fase (`FASES_DE_IMPLEMENTACION.md`) |
| 5 | Confirmar hechos de proceso (**máquinas cargadas en el maestro de todas las plantas** —una planta sin máquinas no podrá registrar cargas desde DEC-04—, eventual **excepción «máquina no identificada»** con su justificación —hoy no existe—, jornadas con producción cero, destinos externos, «centro de clasificación», **lista de parámetros de inspección que deberían ser obligatorios —hoy ninguno lo es—** y la **unidad de `transport_density` en el despacho de huevos**) | Yolinel / Maira | Condiciones previas de las fases; las de máquinas, «máquina no identificada», parámetros y `transport_density` no bloquean lo ya implementado en B1 |
| 6 | Tras UAT: paridad, pruebas de navegador dirigidas de las dos correcciones (peso negativo, máquinas por planta), confirmar vigencia de `qa.*` y rotar solo si sigue vigente | Equipo técnico | `TECHNICAL_RETEST_READY` |

**Punto 4-bis, explícito.** Tras las ratificaciones del 22-12-2026 y del **23-12-2026** quedan `PENDING`: **DEC-02, DEC-06, DEC-08, DEC-10, DEC-11, DEC-13** y **DEC-14**, más la **parte `KNOWN_ZERO` de DEC-09** (con la alternativa B, «al menos una cantidad > 0») y el **tope de transferencia** de DEC-04 (y la alternativa C). Están ratificadas e implementadas **DEC-12** y la **parte común de DEC-09** (rechazar una recolección sin ninguna cantidad informada), en `e2b15db`, y **DEC-04** (incubadora en la carga y nacedora en la transferencia, de la planta del evento, solo registros nuevos, sin retroactividad, no intercambiables, planta derivada de la máquina, sin «máquina no identificada»), en `d2c4a3c` (`RR-37`). Lo ejecutado antes por contención (seguimiento de frontend `9215a09` y C-3 `ab05da2`) fue lo recomendado que **no** exige ratificación de dominio. Una petición general de «ejecutar lo recomendado» **no equivale a ratificar** ninguna decisión: el mandato exige ratificación expresa de cada una y varias requieren confirmación del cliente (máquinas cargadas, jornadas con producción cero, ventas a terceros, «centro de clasificación», parámetros de inspección obligatorios, lotes manuales con granja ficticia).

## Observaciones

- `TENANT_RESOURCE_CLASSIFICATION.md` clasifica `breeds` como GLOBAL y como «TENANT derivado» a la vez; se corrige cuando DEC-14 se ratifique.
- El comentario de cabecera de `scripts/verify_runtime_sha.sh` dice que las imágenes solo se reconstruyen si el push toca `backend/**` o `frontend/**`; el flujo vigente no tiene filtro de rutas (SPEC 017 D-C3). La lógica de comparación por árboles sigue siendo válida; solo el comentario está desactualizado.
- Observación menor heredada: crear un lote con una granja ajena responde 403 y con una inexistente no, lo que distingue lo ajeno de lo inexistente.
- `qa.*`: no se rotó ninguna credencial (UAT inaccesible y la vigencia de la autorización del 14-12-2026 no se pudo confirmar).
