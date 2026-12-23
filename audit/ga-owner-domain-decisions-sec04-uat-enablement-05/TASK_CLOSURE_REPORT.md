# TASK CLOSURE REPORT — GA-OWNER-DOMAIN-DECISIONS-SEC04-UAT-ENABLEMENT-05

**Fecha:** 22-12-2026 · **Proyecto:** Global Avícola · **Resultado:** documentación y seguridad de pruebas completas; **la contención SEC-04-01 C-1/C-2 fue autorizada por la propietaria y quedó aplicada en `develop`**; el 22-12-2026 se aplicaron además, a petición de la propietaria, lo recomendado que no requiere ratificación de dominio: el **seguimiento de frontend** (`9215a09`) y la **contención menor C-3** (`ab05da2`); las decisiones de dominio (incluida DEC-14) y la recuperación de UAT quedan pendientes de personas externas a esta sesión.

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
FINAL_SHA = véase el informe de la conversación (un archivo no puede contener su propio SHA)
REMOTE_DEVELOP_SHA / REMOTE_SHA_MATCH = véase el informe de la conversación
MAIN_SHA = 81ef5c795c34d8bea9ea568bed1134c026f66842  (sin cambios)
```

## Decisiones (ninguna ratificada; ninguna lista para implementar)

Hallazgo previo: **ninguna de las nueve queda resuelta por un contrato ya aprobado** (`FICHAS_CONSOLIDADAS_V2.md` §1). Detalle por fila en `MATRIZ_APROBACION_V2.csv`.

```text
DEC02: RECOMMENDATION = fase 1 correcciones gobernadas de huevos no aprobados · APPROVED_CONTRACT = NONE (choca con GA-REM-005 y OD-19 §18) · CLIENT_CONFIRMATION_REQUIRED = SI · OWNER_RATIFICATION = PENDING · IMPLEMENTATION_READY = NO
DEC04: RECOMMENDATION = incubadora en carga / nacedora en transferencia, de la planta del evento, solo nuevos · APPROVED_CONTRACT = NONE (SPEC 021 B5 solo diseño) · CLIENT_CONFIRMATION_REQUIRED = SI · PENDING · NO
DEC06: RECOMMENDATION = destino por tipo: granja propia (fase 1) o externo catalogado (fase 2) · APPROVED_CONTRACT = PARTIAL_ADJACENT (OD-10.b entre unidades) · CLIENT_CONFIRMATION_REQUIRED = SI · PENDING · NO
DEC08: RECOMMENDATION = planta como ubicación del lote de incubadora (columna opcional) · APPROVED_CONTRACT = NONE · SI · PENDING · NO
DEC09: RECOMMENDATION = UNKNOWN rechazado; KNOWN_ZERO solo si el proceso lo confirma; POSITIVE válida · APPROVED_CONTRACT = NONE (analogías UNKNOWN y RR-29) · SI · PENDING · NO
DEC10: RECOMMENDATION = destino por tipo y transporte obligatorio hacia planta incubadora, una sola solución con DEC-11 · APPROVED_CONTRACT = NONE · SI · PENDING · NO
DEC11: RECOMMENDATION = «Planta incubadora destino» con integridad referencial; la entidad destino no es una máquina · APPROVED_CONTRACT = NONE · CLIENT_CONFIRMATION_REQUIRED = NO (consulta a la base real) · PENDING · NO
DEC12: RECOMMENDATION = un validador y un componente; al menos un parámetro válido; obligatoriedad según procedimiento aprobado · APPROVED_CONTRACT = PARTIAL_ADJACENT (SPEC 015 D3, RR-28) · SI · PENDING · NO
DEC13: RECOMMENDATION = evento nuevo de la planta del lote; si no la indica hereda · APPROVED_CONTRACT = NONE · SI · PENDING · NO
DEC14: RECOMMENDATION = contención C-1/C-2 y después modelo A (plataforma) o C (híbrido) · APPROVED_CONTRACT = NONE · SI (consulta a la base real) · OWNER_RATIFICATION = PENDING (la contención C-1/C-2 sí fue autorizada y aplicada el 22-12-2026; el modelo definitivo sigue pendiente) · IMPLEMENTATION_READY = NO
```

**Nada de esto cambió el 22-12-2026.** Lo ejecutado fue únicamente lo recomendado que **no** requiere ratificación de dominio: el seguimiento de frontend (`9215a09`) y la contención menor C-3 (`ab05da2`). Una petición general de «ejecutar lo recomendado» **no equivale a ratificar** ninguna de las nueve decisiones ni DEC-14: el mandato exige ratificación expresa de cada una y varias requieren confirmación del cliente (máquinas cargadas, jornadas con producción cero, ventas a terceros, «centro de clasificación», parámetros de inspección, lotes manuales con granja ficticia).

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
PRODUCT_CODE_CHANGED = YES  (backend/app/masters/service.py en c5685c7 · backend/app/lots/service.py en ab05da2 · frontend en 9215a09: frontend/src/pages/masters/MasterListPage.tsx y frontend/public/locales/{es,en}/translation.json)
NEW_MIGRATIONS = 0
NEW_DEFECTS_FIXED = 1  (SEC-04-01: aislamiento de escritura de razas y fases, C-1/C-2; C-3 cierra dentro del mismo hallazgo la validación de la raza del lote)
UNAUTHORIZED_DOMAIN_CHANGES = 0  (la contención C-1/C-2 se aplicó con autorización expresa de la propietaria; C-3 no introduce regla de dominio nueva —no cruza raza-línea ni raza-empresa—; DEC-14 sigue sin ratificar)
```

Además de los cambios de producto en `backend/app/masters/service.py`, `backend/app/lots/service.py` y el frontend (`MasterListPage` y los locales es/en), se agregaron pruebas, documentos y un guion de verificación de solo lectura. Sin migraciones y sin cambio de esquema.

## Pruebas

```text
SECURITY_TARGETED = PASS  (SEC-04-01: 23 casos en verde, sin xfail, commit af0a403; matriz de 14 catálogos: 86 passed; mutación M1-M8 sobre masters/service.py: 8/8 KILLED, tras cerrar M5 con una prueba de 403 sobre id inexistente; regresión posterior de 14 archivos de aislamiento y maestros: en verde)
BACKEND_TARGETED = PASS  (las mismas, más C-3: 8 casos nuevos en backend/tests/test_sec04_01_c3_lot_breed_05.py —RED 4 fallos → GREEN 8—, 50 archivos de lotes y aislamiento en verde y mutación M1..M6 6/6 KILLED sobre lots/service.py; evidencia C3-targeted.log y C3-mutaciones.log)
FRONTEND_TARGETED = PASS  (seguimiento 9215a09: prueba nueva de 4 casos en frontend/src/pages/masters/__tests__/sec0401.globalCatalogsReadOnly.test.tsx, RED 2 fallos → GREEN 4; regresión focalizada de maestros y auth 7 archivos / 46 pruebas passed; evidencia F1-frontend-global-readonly.log)
E2E_TARGETED = NOT_RUN
FULL_REGRESSION = PASS  (backend completo con el arnés: 2358 passed, 60 skipped, 0 failed, 0 errores, 34 min 58 s, sobre el commit de implementación c5685c7 más la prueba nueva de af0a403; evidencia S8-regresion-completa-c1c2.log) · tras C-3 (ab05da2, producto idéntico): PASS con el arnés completo — 2366 passed, 60 skipped, 0 failed, 0 errores, 35 min 51 s (= las 2358 previas + las 8 de C-3); evidencia S9-regresion-completa-c3.log
FULL_REGRESSION_FRONTEND = PASS  (vitest run completo: 139 archivos / 868 pruebas passed, 0 failed; npx tsc -b y npx vite build limpios —solo avisos preexistentes de Rollup—; evidencia F1-frontend-global-readonly.log)
```

## Estado final

```text
BREEDER_PRODUCTION_S1 = PARTIAL
HATCHERY_S2 = PARTIAL
SEC04_01 = CONTAINED (C-1/C-2/C-3 aplicadas y seguimiento de frontend aplicado, DEC-14 pendiente)
DOMAIN_DECISIONS_PENDING = 10 (nueve + DEC-14), más DEC-03, DEC-05 y el tope de transferencia de la sesión 1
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

Pendiente tras la contención: (1) ratificar DEC-14 (modelo definitivo A, B o C) y, con él, el cierre de `SEC04_01`; (2) ratificar las nueve decisiones de dominio (DEC-02/04/06/08/09/10/11/12/13), que siguen `PENDING`; (3) la limitación OD-14.d (ampliar `_CONTROL_GLOBAL` toca una superficie certificada de OD-14); (4) la recuperación de UAT y el retest. El seguimiento de frontend (`9215a09`) y la contención menor C-3 (`ab05da2`) quedaron **aplicados** el 22-12-2026; la regresión completa del backend tras C-3 **pasó** (PASS: 2366 passed, 60 skipped, 0 failed, 0 errores, 35 min 51 s, sobre `ab05da2` con producto idéntico; evidencia `S9-regresion-completa-c3.log`). `FINAL_SHA` se registra en el chat.

## Acciones, responsables y compuertas

| # | Acción | Responsable | Compuerta que desbloquea |
|---|---|---|---|
| 1 | Crear Proxy Host y certificado de `avicola.globaldv.net`; verificar contenedores e imágenes (`ORDEN_DE_INTERVENCION_UAT.md`) | Administrador del servidor | Paridad, retest técnico, rotación `qa.*` |
| 2 | ~~Autorizar o no la contención C-1/C-2 de razas y fases~~ — **AUTORIZADA y APLICADA** el 22-12-2026 (`c5685c7`, pruebas `af0a403`) | Propietaria | `SEC04_01 = CONTAINED` ✅ |
| 2-bis | ~~Confirmar el alcance y ejecutar el seguimiento en frontend (ocultar/desactivar la edición de razas y fases para roles de empresa)~~ — **APLICADO** el 22-12-2026 (`9215a09`): `MasterListPage` muestra `breeds` y `productive-phases` de solo lectura a quien no es SuperAdmin, sin Nuevo/Editar/Desactivar/Reactivar y con aviso i18n es/en; 4 casos nuevos (RED 2 → GREEN 4), frontend completo 139 archivos / 868 pruebas | Propietaria + equipo técnico | Interfaz coherente con la contención ✅ |
| 2-ter | ~~Contención menor C-3 (validar `breed_id` al crear un lote y al cambiar la raza)~~ — **APLICADA** el 22-12-2026 (`ab05da2`): `400 BR-07` «Raza no encontrado» / «Raza inactiva»; 8 casos nuevos, 50 archivos de lotes/aislamiento en verde, mutación 6/6 KILLED | Equipo técnico | Integridad de la referencia de raza en lotes ✅ (regresión completa tras C-3 **PASS**: 2366 passed, 60 skipped, 0 failed, 35 min 51 s; `S9-regresion-completa-c3.log`) |
| 2-quater | Limitación OD-14.d: la autoridad global **sin empresa seleccionada** crea razas y fases pero un `PUT`/`DELETE` le da `404` por el filtro *fail-closed*; ampliar `_CONTROL_GLOBAL` toca una superficie certificada de OD-14 | Propietaria + equipo técnico (decisión de dominio) | Superficie completa de catálogos globales |
| 3 | Responder DEC-14 (¿razas propias por empresa?) y las consultas de la sección 7 de `DEC14_…` | Propietaria + administrador | Modelo definitivo de catálogos |
| 4 | Ratificar, modificar o rechazar DEC-02/04/06/08/09/10/11/12/13 (siguen `PENDING`: la ejecución de C-3 y del seguimiento de frontend no las ratifica) | Propietaria | Una SPEC por fase (`FASES_DE_IMPLEMENTACION.md`) |
| 5 | Confirmar hechos de proceso (máquinas cargadas, jornadas con producción cero, destinos externos, «centro de clasificación», parámetros de inspección) | Yolinel / Maira | Condiciones previas de las fases |
| 6 | Tras UAT: paridad, pruebas de navegador dirigidas de las dos correcciones (peso negativo, máquinas por planta), confirmar vigencia de `qa.*` y rotar solo si sigue vigente | Equipo técnico | `TECHNICAL_RETEST_READY` |

**Punto 4, explícito.** Las **nueve decisiones de dominio** (DEC-02/04/06/08/09/10/11/12/13) y **DEC-14** siguen `PENDING`. Solo se ejecutó lo recomendado que **no** exige ratificación de dominio (seguimiento de frontend `9215a09` y C-3 `ab05da2`). Una petición general de «ejecutar lo recomendado» **no equivale a ratificar** ninguna de ellas: el mandato exige ratificación expresa de cada una y varias requieren confirmación del cliente (máquinas cargadas, jornadas con producción cero, ventas a terceros, «centro de clasificación», parámetros de inspección, lotes manuales con granja ficticia).

## Observaciones

- `TENANT_RESOURCE_CLASSIFICATION.md` clasifica `breeds` como GLOBAL y como «TENANT derivado» a la vez; se corrige cuando DEC-14 se ratifique.
- El comentario de cabecera de `scripts/verify_runtime_sha.sh` dice que las imágenes solo se reconstruyen si el push toca `backend/**` o `frontend/**`; el flujo vigente no tiene filtro de rutas (SPEC 017 D-C3). La lógica de comparación por árboles sigue siendo válida; solo el comentario está desactualizado.
- Observación menor heredada: crear un lote con una granja ajena responde 403 y con una inexistente no, lo que distingue lo ajeno de lo inexistente.
- `qa.*`: no se rotó ninguna credencial (UAT inaccesible y la vigencia de la autorización del 14-12-2026 no se pudo confirmar).
