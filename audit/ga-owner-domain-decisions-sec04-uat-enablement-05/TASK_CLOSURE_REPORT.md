# TASK CLOSURE REPORT — GA-OWNER-DOMAIN-DECISIONS-SEC04-UAT-ENABLEMENT-05

**Fecha:** 22-12-2026 · **Proyecto:** Global Avícola · **Resultado:** documentación y seguridad de pruebas completas; **la contención SEC-04-01 C-1/C-2 fue autorizada por la propietaria y quedó aplicada en `develop`**; las decisiones de dominio (incluida DEC-14), el seguimiento en frontend y la recuperación de UAT quedan pendientes de personas externas a esta sesión.

## Repository

```text
REPOSITORY = GlobalAvicola (dvconsultores/GlobalAvicola)
BRANCH = develop
BASELINE_SHA = 8e6070be0d9e65d92e2f72930617bb255fbb82f4
TEST_COMMIT = 543d833  (pruebas de seguridad, sin código de producto)
IMPLEMENTATION_COMMIT_C1C2 = c5685c793947c4f12d3fad4ef1e4eb62a49cc897  (contención SEC-04-01 C-1/C-2 en backend/app/masters/service.py)
TEST_EVIDENCE_COMMIT_C1C2 = af0a403210d15953a243cce75bec80ee8bec8423  (pruebas y evidencia de la contención)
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

## Seguridad

```text
SEC04_01_CLASSIFICATION = ALTA en integridad y disponibilidad entre empresas; BAJA en confidencialidad
GLOBAL_OR_TENANT_CATALOG = GLOBAL por diseño documentado (contradicho en la misma tabla de clasificación); hasta la contención el código de escritura los trataba como de empresa, y desde C-1 escritura solo para la autoridad global
CROSS_TENANT_READ = PERMITIDA por diseño (catálogo compartido); solo viaja el id de la línea genética; sin datos sensibles
CROSS_TENANT_WRITE = EXPLOTABLE y demostrada antes de la contención (alta 201, edición 200, baja 204 en breeds y productive-phases; raza colgada de la línea de otra empresa 201)
SECURITY_CONTAINMENT = C-1/C-2 APLICADAS el 22-12-2026 con autorización expresa de la propietaria (commit c5685c7): `_CATALOGOS_SOLO_AUTORIDAD_GLOBAL` {breeds, productive_phases} + `_exigir_autoridad_global()` (403 en alta, edición y baja si el actor no es autoridad global, antes de resolver la fila) + `_verificar_linea_genetica` para razas vía `verificar_catalogo_de_empresa`; la autoridad global sin empresa solo admite líneas de plataforma (OD-14.d)
SEC04_01 = CONTAINED (C-1/C-2 aplicadas, DEC-14 pendiente)
SEC04_01_C3 = NO APLICADA (validar breed_id en el alta de lote; mejora anotada, no solicitada)
CROSS_TENANT_READ_AFTER_CONTAINMENT = SIN CAMBIOS (ambas empresas siguen viendo razas y fases)
DEC14_STATUS = PENDING_OWNER_DECISION (el modelo definitivo A/B/C sigue sin ratificar)
```

Consecuencias declaradas de la contención:

- **Funcional.** Un rol de empresa que antes editaba razas o fases ahora recibe `403`. La interfaz (`frontend/src/App.tsx`) sigue mostrando esas pantallas como editables, de modo que el usuario de empresa verá el `403` al guardar: **queda pendiente ocultar o desactivar esa edición en el frontend** (no implementado; requiere confirmación de alcance).
- **Limitación conocida (OD-14.d).** La autoridad global **sin empresa seleccionada** puede crear razas y fases, pero un `PUT`/`DELETE` le responde `404` por el filtro de inquilino *fail-closed* preexistente; con empresa seleccionada puede todo.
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
PRODUCT_CODE_CHANGED = YES  (solo backend/app/masters/service.py, en el commit c5685c7)
NEW_MIGRATIONS = 0
NEW_DEFECTS_FIXED = 1  (SEC-04-01: aislamiento de escritura de razas y fases, C-1/C-2)
UNAUTHORIZED_DOMAIN_CHANGES = 0  (la contención se aplicó con autorización expresa de la propietaria; DEC-14 sigue sin ratificar)
```

Además del cambio de producto en `backend/app/masters/service.py`, se agregaron pruebas, documentos y un guion de verificación de solo lectura. Sin migraciones y sin cambio de esquema.

## Pruebas

```text
SECURITY_TARGETED = PASS  (SEC-04-01: 23 casos en verde, sin xfail, commit af0a403; matriz de 14 catálogos: 86 passed; mutación M1-M8 sobre masters/service.py: 8/8 KILLED, tras cerrar M5 con una prueba de 403 sobre id inexistente; regresión posterior de 14 archivos de aislamiento y maestros: en verde)
BACKEND_TARGETED = PASS  (las mismas)
FRONTEND_TARGETED = NOT_RUN
E2E_TARGETED = NOT_RUN
FULL_REGRESSION = PASS  (backend completo con el arnés: 2358 passed, 60 skipped, 0 failed, 0 errores, 34 min 58 s, sobre el commit de implementación c5685c7 más la prueba nueva de af0a403; evidencia S8-regresion-completa-c1c2.log)
```

## Estado final

```text
BREEDER_PRODUCTION_S1 = PARTIAL
HATCHERY_S2 = PARTIAL
SEC04_01 = CONTAINED (C-1/C-2 aplicadas, DEC-14 pendiente)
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

Pendiente tras la contención: (1) ocultar o desactivar en frontend la edición de razas y fases para roles de empresa; (2) ratificar DEC-14 (modelo definitivo A, B o C) y, con él, el cierre de `SEC04_01`; (3) la contención menor C-3; (4) la recuperación de UAT y el retest. `FINAL_SHA` se registra en el chat.

## Acciones, responsables y compuertas

| # | Acción | Responsable | Compuerta que desbloquea |
|---|---|---|---|
| 1 | Crear Proxy Host y certificado de `avicola.globaldv.net`; verificar contenedores e imágenes (`ORDEN_DE_INTERVENCION_UAT.md`) | Administrador del servidor | Paridad, retest técnico, rotación `qa.*` |
| 2 | ~~Autorizar o no la contención C-1/C-2 de razas y fases~~ — **AUTORIZADA y APLICADA** el 22-12-2026 (`c5685c7`, pruebas `af0a403`) | Propietaria | `SEC04_01 = CONTAINED` ✅ |
| 2-bis | Confirmar el alcance y ejecutar el seguimiento en frontend (ocultar/desactivar la edición de razas y fases para roles de empresa) | Propietaria + equipo técnico | Interfaz coherente con la contención; hoy el usuario de empresa ve `403` al guardar |
| 3 | Responder DEC-14 (¿razas propias por empresa?) y las consultas de la sección 7 de `DEC14_…` | Propietaria + administrador | Modelo definitivo de catálogos |
| 4 | Ratificar, modificar o rechazar DEC-02/04/06/08/09/10/11/12/13 | Propietaria | Una SPEC por fase (`FASES_DE_IMPLEMENTACION.md`) |
| 5 | Confirmar hechos de proceso (máquinas cargadas, jornadas con producción cero, destinos externos, «centro de clasificación», parámetros de inspección) | Yolinel / Maira | Condiciones previas de las fases |
| 6 | Tras UAT: paridad, pruebas de navegador dirigidas de las dos correcciones (peso negativo, máquinas por planta), confirmar vigencia de `qa.*` y rotar solo si sigue vigente | Equipo técnico | `TECHNICAL_RETEST_READY` |

## Observaciones

- `TENANT_RESOURCE_CLASSIFICATION.md` clasifica `breeds` como GLOBAL y como «TENANT derivado» a la vez; se corrige cuando DEC-14 se ratifique.
- El comentario de cabecera de `scripts/verify_runtime_sha.sh` dice que las imágenes solo se reconstruyen si el push toca `backend/**` o `frontend/**`; el flujo vigente no tiene filtro de rutas (SPEC 017 D-C3). La lógica de comparación por árboles sigue siendo válida; solo el comentario está desactualizado.
- Observación menor heredada: crear un lote con una granja ajena responde 403 y con una inexistente no, lo que distingue lo ajeno de lo inexistente.
- `qa.*`: no se rotó ninguna credencial (UAT inaccesible y la vigencia de la autorización del 14-12-2026 no se pudo confirmar).
