# TASK CLOSURE REPORT

**TASK_ID:** `GA-CORRECT-URL-RUNTIME-CERTIFICATION-AND-OWNER-UAT-GATE-06` · **Fecha:** 25-12-2026 · **Proyecto:** Global Avícola ·
**Naturaleza de la misión:** documental y de verificación de **solo lectura**. No se tocó código de producto, ni ramas, ni
infraestructura: `PR_CREATED = NO`, `MAIN_CHANGED = NO`, `PRODUCTION_DEPLOYED = NO`.

**Hecho central.** La propietaria corrigió la URL del ambiente: la vigente es **`https://avicola.soluciones-innova.net/login`**
y **no** `avicola.globaldv.net`. Medido el 25-12-2026: ese host responde, con DNS y TLS válidos, y sirve **`develop` `029fcee`**
(no `main`), con `DEPLOYMENT_PARITY = PASS`. El bloqueo descrito en el diagnóstico anterior (NPM sin *Proxy Host* y TLS
`unrecognized name` sobre `avicola.globaldv.net`) **no aplica** al ambiente vigente. Falta únicamente que el administrador
entregue las cuentas de prueba para poder ejercitar el retest.

### Repository

```text
PROJECT = GLOBAL_AVICOLA
BRANCH = develop
LOCAL_SHA_AT_START = 029fceedd2cf85fd0a39d3673cc920c530c49d5c
FINAL_SHA = véase el informe de la conversación (un archivo no puede contener su propio SHA)
REMOTE_DEVELOP_SHA = 029fceedd2cf85fd0a39d3673cc920c530c49d5c   (git ls-remote origin refs/heads/develop)
REMOTE_MAIN_SHA = 81ef5c795c34d8bea9ea568bed1134c026f66842   (git ls-remote origin refs/heads/main)
REMOTE_SHA_MATCH = PASS (al inicio)
LOCAL_SHA_EQUALS_REMOTE_DEVELOP = YES
DIFF_5CB6015_A_029FCEE_EN_CODIGO = VACÍA  (git diff 5cb6015 029fcee -- backend/ frontend/ e2e/ sin diferencias)
PRODUCT_CODE_CHANGED = NO  (misión documental: solo archivos nuevos o editados bajo audit/ga-correct-url-runtime-certification-06/)
NEW_MIGRATIONS = 0  (cabeza Alembic k6f7a8b9c0d1, rutas 244, tablas 65; sin cambio)
```

### Environment

```text
CORRECT_URL = https://avicola.soluciones-innova.net/login
ENVIRONMENT = UAT
DEPLOYMENT_BRANCH = develop   (inferida por SHA; tag Docker NOT_PROVEN_DIRECTLY)
DNS = PASS
TLS = PASS
HTTPS = PASS
LOGIN_PAGE = PASS
ENVIRONMENT_IDENTIFIED = YES
IDENTITY_PROOF_1_SHA_DE_DEVELOP = PASS
IDENTITY_PROOF_2_BACKEND_ENVIRONMENT_DEVELOPMENT = PASS
IDENTITY_PROOF_3_PIPELINE_DEV_IMAGE_POR_PUSH_A_DEVELOP = PASS
NOT_PROVEN_DIRECTLY = DOCKER_IMAGE_TAG · BACKEND_SERVICE · FRONTEND_SERVICE · ORIGIN_IP   (sin SSH ni acceso al administrador de contenedores; origen tras Cloudflare)
GLOBALDV_ES_EL_AMBIENTE_VIGENTE = NO
```

Base: `ENVIRONMENT_IDENTITY.md` §1-§3 y §6. `GET /login` = `200` por HTTP/2, sin redirecciones y sin `-k`, con certificado
Let's Encrypt de SAN comodín `*.soluciones-innova.net` vigente del 27-11-2026 al 25-02-2027 (`RUNTIME_VERIFICATION.md` §2-§3).

### Runtime

```text
EXPECTED_SHA = 029fceedd2cf85fd0a39d3673cc920c530c49d5c
BACKEND_SHA = 029fceedd2cf85fd0a39d3673cc920c530c49d5c    (GET /api/v1/version, environment "development")
FRONTEND_SHA = 029fceedd2cf85fd0a39d3673cc920c530c49d5c   (GET /version.json)
DEPLOYMENT_PARITY = PASS  (verify_runtime_sha.sh contra 029fcee… → PASS, rc=0; contra-prueba con 81ef5c7 → FAIL, esperado)
PUBLIC_CONTENT_VERIFICATION = PASS (huellas; sin ejercitar pantallas con sesión)
SESSION_EXERCISED = NO  (sin cuentas de prueba)
PUBLIC_API_REQUIRES_AUTH = YES  (401 en /api/v1/operations y /api/v1/masters/breeds)
API_DOCS_PUBLICA = NO  (/openapi.json y /docs devuelven la SPA)
PRODUCTION_URL = https://avicola.liderpollo.online  (main 81ef5c7, environment "production"; no tocada)
DESPLIEGUES_EJECUTADOS_EN_ESTA_MISION = 0
```

Base: `RUNTIME_VERIFICATION.md` §4-§7 y `FEATURE_FINGERPRINTS.md` §1-§5. Lo verificado en el contenido servido son **huellas**
(locales es/en idénticos byte a byte al repositorio y cadenas del bundle público), no comportamiento observado: **ninguna
pantalla se ejercitó con sesión**.

### Reproductoras–Producción

```text
RP_S1_05B = FIXED_IN_RUNTIME_BY_FINGERPRINT  (no ejercitado con sesión)
DEC10_DEC11 = IMPLEMENTED_AND_DEPLOYED_BY_SHA
TRANSPORT_DESTINATION = IMPLEMENTED_AND_DEPLOYED_BY_SHA  (RR-40, RR-41)
REQUIRED_FEATURES_DEPLOYED = YES  (paridad PASS; ancestros verificados: 5ac2af3, 1c60d5c, e2b15db, d2c4a3c, 1aa2236, ad92aca, eda0d01, 7158d26, c5685c7, ab05da2, 9215a09)
EXERCISED_IN_PUBLIC_BROWSER = NO  (sin cuentas de prueba)
```

Base: `FEATURE_FINGERPRINTS.md` §2-§5 y `YOLINEL_RETEST_READINESS.md` §3. RP-S1-05B: la huella del bundle público es la
validación de peso no negativo y numérico (`5ac2af3`) con la clave `operations.weightNonNegative`, presente en el bundle
servido y en el repositorio. DEC-10/DEC-11: `operations.dispatchDestinationPlant` junto a la opción `farm` (`ad92aca`,
`RR-40`/`RR-41`).

### Incubadora

```text
HAT_S2_05 = FIXED_BY_SHA  (lógica minificada, sin cadena literal)
DEC06_PHASE1 = IMPLEMENTED_AND_DEPLOYED_BY_SHA
DEC02_PHASE1 = IMPLEMENTED_AND_DEPLOYED_BY_SHA
EXERCISED_IN_PUBLIC_BROWSER = NO  (sin cuentas de prueba)
```

Base: `FEATURE_FINGERPRINTS.md` §2, §4 y §5. HAT-S2-05 (`maquinasDeLaPlanta` / `maquinaCompatible`,
`frontend/src/pages/operations/hatcheryMachines.ts`, commit `1c60d5c`) está **minificada** en el bundle y no produce una cadena
literal buscable: su presencia en el runtime público se **infiere** del SHA público idéntico a `029fcee`, de los locales
idénticos byte a byte al repositorio y del commit verificado como ancestro. DEC-06 fase 1 (`eda0d01`, `RR-42`): huella
`operations.destinationFarm` («Granja destino»). DEC-02 fase 1 (`7158d26`, `RR-43`): huellas
`corrections.fields.egg_movements.quantity` y `corrections.eggType.fertile`.

### Security

```text
CROSS_TENANT_MASTER_ACCESS = DENY (LOCAL_SUITE_PASS; runtime público no ejercitado)
CROSS_TENANT_OPERATION_CREATION = DENY (LOCAL_SUITE_PASS; runtime público no ejercitado)
DEC14 = MODELO_A_CLOSED_LOCAL
REAL_DB_PENDING_ADMINISTRATOR
BACKEND_REJECTS_FOREIGN_IDS = YES  (BR-07 «<recurso> no encontrado», backend/app/tenancy.py)
VISUAL_FILTER_IS_NOT_THE_ONLY_DEFENSE = YES
ANTI_ENUMERATION = YES  (lo ajeno = «no encontrado» / 404, nunca 403)
FAIL_CLOSED_SIN_EMPRESA = YES  (company_id nulo → BR-07; OD-14.d)
PUBLIC_RUNTIME_TENANCY_CHECK = NOT_EXERCISED  (sin sesión)
PASSWORDS_RESET = NO · QA_ACCOUNTS_AVAILABLE = NO · SESSION_EXERCISED = NO
SEC04_01 = CLOSED (modelo A)  (S30 = 117 passed sobre HEAD 5cb6015; sin código ni migración nuevos en la fase D)
HUECOS_DE_COBERTURA_CONOCIDOS = 2  (paginación explícita de hatcheries; ruta anidada /masters/hatcheries/{id}/hatchers sin prueba propia de SuperAdmin)
```

Base: `SECURITY_VERIFICATION.md` §1-§5 y §8-§9. **Honradez:** todo el aislamiento certificado es `LOCAL_SUITE_PASS` —la suite
certificada del repositorio sobre el mismo código que corre en UAT (SHA idéntico y `git diff` vacío entre `5cb6015` y
`029fcee`)—. **No** hay `PUBLIC_RUNTIME_PASS` de aislamiento porque no hay cuentas ni sesión.

### Historical Regression

```text
HATCHERY_V4_PRELOAD = PRESERVED
BR03_UNKNOWN_SAFETY = PRESERVED
O15_UNKNOWN_AGGREGATION = PRESERVED
O23_NULL_TO_MASTER = PRESERVED
BREEDER_CRIA_SESSION2 = PRESERVED
USER_BUSINESS_UNIT_PANEL = PRESERVED
S31_TARGETED_REGRESSION_BACKEND = PASS  (308 passed, 3 warnings in 154.77s · RC=0 · sobre HEAD 029fceedd2cf85fd0a39d3673cc920c530c49d5c)
S32_TARGETED_REGRESSION_FRONTEND = PASS  (2 files passed, 10 tests passed)
FULL_REGRESSION_PREVIA_BACKEND = 2508 passed, 60 skipped  (S25-regresion-completa-c-dec02.log; S27-regresion-postmutacion-c-dec02-backend.log)
FULL_REGRESSION_PREVIA_FRONTEND = 146 archivos · 972 passed + 1 skipped  (S26-frontend-completo-c-dec02.log; S28-frontend-postmutacion-c-dec02.log; tsc -b rc=0 y vite build OK)
HEAD_DE_LAS_MEDICIONES_COMPLETAS = 5cb6015  (código idéntico al de 029fcee)
TARGETED_RERUN_IS_PUBLIC_RUNTIME_EVIDENCE = NO
```

`s31` cubrió (todas bajo `backend/tests/`): `test_cutover_hatchery_v4_br03_unknown.py`,
`test_cutover_hatchery_v4_o15.py`, `test_cutover_hatchery_v4_od02.py`, `test_cutover_hatchery_v4.py`,
`test_uat_s2_o23_null_to_master.py`, `test_uat_s2_operations_pins.py`,
`test_uat_s2_owner_decisions_a/b/c/cat.py`, `test_uat_breeder_hatchery_s2_houses_tenancy.py`,
`test_uat_breeder_hatchery_s2_masters_tenancy.py`, `test_uat_breeder_hatchery_s2_weights.py`,
`test_sec04_01_shared_catalogs_05.py`, `test_sec04_01_c3_lot_breed_05.py` y `test_tenancy_catalog_matrix_05.py`; `s32` cubrió
`frontend/src/pages/users/__tests__/gaFe02.userBuPanel.test.tsx` y `uatAdminRbac.userBuPanel.test.tsx`.

**Alcance de esta evidencia.** La regresión dirigida se ejecutó en la **máquina del equipo técnico** con la **base de pruebas
aislada del arnés** (PostgreSQL en espacio de usuario, base reseteada y migrada desde cero hasta `k6f7a8b9c0d1`, `tablas=65`,
seeds aplicados) y **no contra el ambiente público**: es **evidencia de código**, no de runtime público. Detalle en
`SECURITY_VERIFICATION.md` §6 y §7.

### Retest

```text
RETEST_BREEDER_PACKAGE = READY  (URL y versión actualizadas: https://avicola.soluciones-innova.net/login · 029fcee)
RETEST_HATCHERY_PACKAGE = READY
QA_ACCOUNTS = NOT_AVAILABLE  (reset autorizado el 14-12-2026 para la base de pruebas pero sin acceso a esa base; no ejecutado)
TEST_DATA_AVAILABLE = NOT_VERIFIED  (requiere sesión)
HALLAZGOS_TOTAL = 13 · CORREGIDOS_Y_RETESTABLES = 13  (RP-S1-01..05B · HAT-S2-01..07; FIXED_RETESTABLE = corregido en el código servido, no re-probado en el navegador)
ALCANCE_EXCLUIDO_DE_LA_ACEPTACION = 4 puntos por decisión o dato del cliente (DEC-09 KNOWN_ZERO/alternativa B · DEC-04 tope de transferencia · DEC-06 fase 2 · DEC-02 fase 2)
TECHNICAL_RETEST_READY = YES  (condicionado a la entrega de cuentas)
OWNER_UAT_READY = NO  (faltan cuentas y verificación de los datos de prueba)
```

Base: `YOLINEL_RETEST_READINESS.md` §1-§8 y los paquetes
`audit/ga-uat-breeder-production-s1-hatchery-s2/RETEST_BREEDER_PRODUCTION_S1.md` y `RETEST_HATCHERY_S2.md`, ya con la URL
vigente y la versión `029fcee`.

### Deployment

```text
PR_CREATED = NO
MAIN_CHANGED = NO
PRODUCTION_DEPLOYED = NO
DESPLIEGUES_EJECUTADOS_EN_ESTA_MISION = 0
DEVELOP_DESPLEGADO_EN_PRODUCCION = NO
PRODUCCION_PERMANECE_EN_MAIN = YES  (81ef5c795c34d8bea9ea568bed1134c026f66842)
```

### Final Decision

```text
CORRECT_ENVIRONMENT_IDENTIFIED = YES
UAT_INFRASTRUCTURE = HEALTHY
DEPLOYMENT_PARITY = PASS

BREEDER_PRODUCTION_S1 = PARTIAL  (corregido y desplegado, falta ejercitarlo con cuentas; exclusiones por KNOWN_ZERO)
HATCHERY_S2 = PARTIAL  (corregido y desplegado, falta ejercitarlo con cuentas; exclusiones: tope de transferencia, fase 2 de DEC-06 y fase 2 de DEC-02)

TECHNICAL_RETEST_READY = YES  (condicionado a cuentas)
FULL_FUNCTIONAL_RETEST_READY = NO

DOMAIN_DECISIONS_PENDING = 4  (+1 verificación del administrador sobre la base real para DEC-14)
OWNER_UAT_READY = NO
OWNER_ACCEPTED = NO
```

---

### Qué cambia respecto del diagnóstico del 22-25 de diciembre

1. **El ambiente vigente es `avicola.soluciones-innova.net` y está sano.** DNS `PASS`, TLS `PASS` (Let's Encrypt, SAN comodín
   `*.soluciones-innova.net`), `GET /login` = `200` por HTTP/2 y sin redirecciones, `DEPLOYMENT_PARITY = PASS` contra
   `develop` `029fcee`. `UAT_INFRASTRUCTURE` pasa de `FAILED` a `HEALTHY` y `DEPLOYMENT_PARITY` de `NOT_PROVEN` a `PASS`.
2. **El bloqueo por NPM/TLS de `globaldv` no aplicaba al ambiente vigente.** El diagnóstico anterior describía
   `avicola.globaldv.net` (NPM sin *Proxy Host*, TLS `unrecognized name` / alerta 112). Ese host sigue rechazando TLS y **no
   afecta** al ambiente vigente; la propietaria **corrigió la URL** y no pidió reparar el host antiguo. No se ejecutó ninguna
   acción de DNS, TLS, proxy ni contenedor sobre ninguno de los dos.
3. **La orden al administrador `ORDEN_DE_INTERVENCION_UAT.md` queda como evidencia histórica** y **queda sustituida** por la
   intervención descrita en `YOLINEL_RETEST_READINESS.md` §5 (entrega o restablecimiento de las cuentas `qa.*` por canal
   seguro, confirmación de los datos de prueba, consulta de solo lectura de DEC-14 §7 y confirmación de que el dominio antiguo
   queda fuera de uso). No se borra ningún documento histórico.
4. **El retest técnico pasa a ser posible en cuanto haya cuentas:** `TECHNICAL_RETEST_READY = YES` (condicionado a cuentas);
   antes era `NO` por UAT inaccesible.

### Única intervención pendiente para el administrador

1. **Entregar o restablecer las cuentas `qa.*`** por canal seguro, con el rol y la unidad de negocio apropiados para
   Reproductoras–Producción e Incubadora en la empresa de pruebas. El restablecimiento en la base de pruebas fue autorizado
   por la usuaria el 14-12-2026, **solo cubre la base de pruebas**, **no cubre producción** y **no se ejecutó**: no hay acceso
   a esa base y no se buscó.
2. **Confirmar los datos de prueba**: plantas incubadoras con sus máquinas cargadas, galpones y lotes de prueba que **no** sean
   de producción (`TEST_DATA_AVAILABLE = NOT_VERIFIED`).
3. **Ejecutar la consulta de solo lectura de DEC-14 §7** sobre la base real y devolver solo recuentos: razas existentes y de
   qué línea/empresa; razas y fases creadas o editadas desde una cuenta de empresa (auditoría, módulo «masters», entidades
   `breed` y `productivephase`); roles de empresa con `masters` de escritura.

Detalle literal en `YOLINEL_RETEST_READINESS.md` §5 (a)-(d).

### Observaciones menores

- **Acoplamiento de granja compartida en pruebas.** `backend/tests/test_full_workflow_audit.py:310` despacha huevos con una
  granja destino fija (`"destination_farm_id": 2`), lo que acopla la prueba a una granja sembrada compartida —el mismo patrón
  de fallo de aislamiento que ya obligó a adaptar otros archivos en misiones anteriores—. No se tocó en esta misión
  documental.
- **Cita de un log con otro nombre.** `audit/ga-owner-domain-decisions-sec04-uat-enablement-05/B2-mutaciones.md` cita
  `S23-frontend-completo-b2.log`, pero el archivo versionado es **`S23-frontend-postmutacion-b2.log`**. Se anota la
  discrepancia; no se editó ese documento histórico.
- **`globaldv` como valor o ejemplo de infraestructura.** `.env.example` (líneas 18 `BACKEND_CORS_ORIGINS` y 115
  `TELEGRAM_MINI_APP_URL`), `docker-compose.yml` (línea 25, default de `BACKEND_CORS_ORIGINS`) y
  `backend/scripts/runtime_connectivity_check.py` (línea 18, ejemplo del docstring) conservan `globaldv` como valor o ejemplo
  de infraestructura: **no se tocaron**. Se sugiere al administrador actualizar `BACKEND_CORS_ORIGINS` /
  `TELEGRAM_MINI_APP_URL` **solo si el despliegue los usa** (el CORS por defecto no aplica al caso vigente: la SPA y la API se
  sirven bajo el mismo origen, `x-served-by: avicola.soluciones-innova.net`).
- **Dos huecos de cobertura** de la matriz de aislamiento, documentados y no ampliados: paginación explícita de `hatcheries` y
  ruta anidada `/masters/hatcheries/{id}/hatchers` sin prueba propia de SuperAdmin.
- **Limitación `OD-14.d` sin cambios:** la autoridad global sin empresa seleccionada crea razas y fases, pero un `PUT`/`DELETE`
  le responde `404` por el filtro *fail-closed*; ampliar `_CONTROL_GLOBAL` toca una superficie certificada de OD-14.
- **El modelo C de DEC-14** queda como alternativa futura **NO implementada** (el modelo B, desaconsejado).

### Evidencias de esta carpeta (`audit/ga-correct-url-runtime-certification-06/`)

| Archivo | Contenido |
|---|---|
| `ENVIRONMENT_IDENTITY.md` | Identificación del repositorio y del ambiente: URL vigente, `ENVIRONMENT = UAT`, pruebas 1-3 de identidad, clasificación de las referencias a `globaldv` y qué cambia respecto del diagnóstico anterior |
| `RUNTIME_VERIFICATION.md` | Mediciones públicas de solo lectura: DNS, TLS, HTTPS y `/login`, rutas de versión, guardia de paridad (y sus contra-pruebas) y contraste con producción |
| `FEATURE_FINGERPRINTS.md` | Huellas del contenido servido (locales es/en idénticos byte a byte y cadenas del bundle), ancestros verificados de las 11 correcciones y limitaciones declaradas |
| `SECURITY_VERIFICATION.md` | Aislamiento multiempresa por tipo de maestro y superficie, DEC-14, regresión dirigida (`S31`/`S32`) y variables finales de seguridad |
| `YOLINEL_RETEST_READINESS.md` | Compuertas del retest técnico y de `OWNER_UAT_READY`, tabla de los 13 hallazgos, alcance excluido e intervención exacta para el administrador |
| `S31-regresion-dirigida-backend.log` | Regresión dirigida de backend: `308 passed, 3 warnings in 154.77s`, `RC=0`, sobre `HEAD` `029fcee…` |
| `S32-regresion-dirigida-frontend.log` | Regresión dirigida de frontend: `2 files passed, 10 tests passed` (panel de unidades de negocio) |
| `TASK_CLOSURE_REPORT.md` | Este informe |

```text
EVIDENCIAS_EN_LA_CARPETA = 6 documentos + 2 logs + este informe
SECRETS_SCAN = 0 coincidencias
```
