# ENVIRONMENT IDENTITY — GA-CORRECT-URL-RUNTIME-CERTIFICATION-AND-OWNER-UAT-GATE-06

**Tarea:** `GA-CORRECT-URL-RUNTIME-CERTIFICATION-AND-OWNER-UAT-GATE-06` · **Fecha:** 25-12-2026 · **Proyecto:** Global Avícola ·
**Naturaleza de este documento:** identificación del ambiente público vigente tras la corrección de URL confirmada por la
propietaria. Los hechos de este documento son **mediciones de hoy (25-12-2026)** desde la máquina del equipo técnico, **solo
lectura** (sin SSH, sin administrador de contenedores, sin llamadas a SAP). No se tocó ningún archivo de producto, ni ramas, ni
infraestructura.

---

## 1. Identificación del repositorio

```text
PROJECT = GLOBAL_AVICOLA (dvconsultores/GlobalAvicola)
BRANCH = develop
LOCAL_SHA = 029fceedd2cf85fd0a39d3673cc920c530c49d5c
REMOTE_DEVELOP_SHA = 029fceedd2cf85fd0a39d3673cc920c530c49d5c   (git ls-remote origin refs/heads/develop)
REMOTE_MAIN_SHA = 81ef5c795c34d8bea9ea568bed1134c026f66842   (git ls-remote origin refs/heads/main)
LOCAL_SHA_EQUALS_REMOTE_DEVELOP = YES
DIFF_DEVELOP_MAIN = main está en 81ef5c7; develop está en 029fcee
DIFF_5CB6015_A_029FCEE_EN_CODIGO = VACÍA  (git diff 5cb6015 029fcee -- backend/ frontend/ e2e/ sin diferencias; 029fcee solo añade documentación y el log S30 bajo audit/)
```

Verificación ejecutada (solo lectura):

```text
$ git rev-parse HEAD                -> 029fceedd2cf85fd0a39d3673cc920c530c49d5c
$ git rev-parse origin/develop      -> 029fceedd2cf85fd0a39d3673cc920c530c49d5c
$ git rev-parse origin/main         -> 81ef5c795c34d8bea9ea568bed1134c026f66842
$ git diff --name-only 5cb6015 029fcee   -> 6 archivos, TODOS bajo audit/ga-owner-domain-decisions-sec04-uat-enablement-05/
```

---

## 2. Identidad del ambiente público (la URL vigente)

**Corrección de URL.** La propietaria confirmó que la URL vigente del ambiente es
**`https://avicola.soluciones-innova.net/login`**. **`avicola.globaldv.net` NO es la dirección vigente** del ambiente.

```text
PUBLIC_URL = https://avicola.soluciones-innova.net/login
PUBLIC_HOST = avicola.soluciones-innova.net
ENVIRONMENT = UAT
DEPLOYMENT_BRANCH = develop   (inferida por SHA, no leída del servidor)
DOCKER_IMAGE_TAG = NOT_PROVEN_DIRECTLY   (esperado :dev, por el workflow de push a develop; ver prueba 3)
BACKEND_SERVICE = NOT_PROVEN_DIRECTLY   (no hay acceso SSH ni al administrador de contenedores desde aquí)
FRONTEND_SERVICE = NOT_PROVEN_DIRECTLY   (no hay acceso SSH ni al administrador de contenedores desde aquí)
ORIGIN_IP = NOT_PROVEN_DIRECTLY   (el sitio está detrás de Cloudflare; la IP de origen no es visible desde fuera)
EXPECTED_SHA = 029fceedd2cf85fd0a39d3673cc920c530c49d5c   (SHA de develop: el ambiente es UAT)
PRODUCTION_URL = https://avicola.liderpollo.online
PRODUCTION_EXPECTED_SHA = 81ef5c795c34d8bea9ea568bed1134c026f66842   (main, intacto)
```

Los campos marcados `NOT_PROVEN_DIRECTLY` son **honestamente no probados de forma directa**: no hay acceso al servidor ni al
gestor de contenedores desde la máquina del equipo técnico y el origen está oculto tras Cloudflare. Aun así, la identidad del
ambiente queda **concluyente** por las pruebas 1-3 de la sección 3.

---

## 3. Pruebas de identificación del ambiente

| # | Prueba | Medición de hoy (25-12-2026) | Qué demuestra | Resultado |
|---|---|---|---|---|
| 1 | SHA en ejecución frente a las ramas remotas | Backend público declara `git_sha = 029fceedd2cf85fd0a39d3673cc920c530c49d5c` (`GET /api/v1/version`); frontend público declara el mismo SHA (`GET /version.json`). Ese SHA es `origin/develop`, **no** `origin/main` (`81ef5c7…`). | El ambiente **no** ejecuta `main`; ejecuta el commit de `develop`. | `PASS` |
| 2 | Autodeclaración del backend | `GET /api/v1/version` devuelve `environment: "development"`. | El backend se identifica como no-producción. | `PASS` |
| 3 | Coherencia con el pipeline declarado | `build_time = 2026-12-25T23:42:55Z` (`/api/v1/version`) es **posterior** al push de `029fcee`. Los workflows `.github/workflows/docker-push-backend-dev.yml` y `docker-push-frontend-dev.yml` construyen en **cada push a `develop`** (sin filtro de rutas, SPEC 017 D-C3) la imagen **`:dev`** con el SHA de ese commit, y **nunca publican `:latest`** (producción se construye desde `main`). | El build público corresponde a un push a `develop` publicado como `:dev`; encaja con `develop` y no con `main`. | `PASS` |

```text
IDENTITY_PROOF_1_SHA_DE_DEVELOP = PASS
IDENTITY_PROOF_2_BACKEND_ENVIRONMENT_DEVELOPMENT = PASS
IDENTITY_PROOF_3_PIPELINE_DEV_IMAGE_POR_PUSH_A_DEVELOP = PASS
IDENTITY_GATE = SUPERADA
ENVIRONMENT_IDENTIFIED = YES
```

**Contraste con producción (otro ambiente, no tocado).** `https://avicola.liderpollo.online/api/v1/version` devuelve
`git_sha 81ef5c795c34d8bea9ea568bed1134c026f66842`, `build 2026-12-15T20:15:46Z`, `environment "production"` (= `main`,
intacto). Es decir, hay **dos ambientes distintos y separados** por SHA: el público corregido es UAT y producción sigue en `main`.

---

## 4. Clasificación de las referencias a `avicola.globaldv.net` en el repositorio

Barrido con `git grep -l "avicola.globaldv.net"` sobre el árbol de trabajo en `029fcee`:

```text
TOTAL_ARCHIVOS_CON_GLOBALDV = 180
ARCHIVOS_BAJO_AUDIT = 167
ARCHIVOS_FUERA_DE_AUDIT = 13   (medido)
```

> Nota de honradez: la delegación enunciaba «6 scripts» de uat/e2e pero enumeraba ocho; la **medición real da 8 scripts**, y
> 13 archivos fuera de `audit/` en total. Se documenta la cifra **medida**.

| Archivo (fuera de `audit/`) | Línea / contenido medido | Clasificación | Acción en esta misión |
|---|---|---|---|
| `.env.example` | líneas 18 (`BACKEND_CORS_ORIGINS`) y 115 (`TELEGRAM_MINI_APP_URL`) | `CONFIGURACIÓN-NO TOCAR EN ESTA MISIÓN` | Ninguna. Son variables de infraestructura de despliegue cuyo valor real fija el administrador; no se sustituyen sin comprender su función y esta misión no autoriza cambios de infraestructura. |
| `docker-compose.yml` | línea 25 (default de `BACKEND_CORS_ORIGINS`) | `CONFIGURACIÓN-NO TOCAR EN ESTA MISIÓN` | Ninguna. Además, el CORS por defecto **no aplica** al caso vigente: la SPA y la API se sirven bajo el mismo origen (`x-served-by: avicola.soluciones-innova.net`). |
| `backend/scripts/runtime_connectivity_check.py` | línea 18 (ejemplo de uso en el docstring) | `CONFIGURACIÓN-NO TOCAR EN ESTA MISIÓN` (ejemplo ilustrativo de herramienta operativa) | Ninguna. |
| `GLOBAL_AVICOLA_PRE_SAP_FINAL_CERTIFICATION.md` | línea 35 (certificación histórica) | `HISTÓRICA-CONSERVAR` | Ninguna; se conserva sin editar. |
| `specs/remediation/ENV-01-ENVIRONMENT-CLASSIFICATION.md` | línea 31 (documento histórico) | `HISTÓRICA-CONSERVAR` | Ninguna; se conserva sin editar. |
| `scripts_uat_cierre_gp_runtime.py` | scripts históricos de certificaciones antiguas | `HISTÓRICA-CONSERVAR` | Ninguna. |
| `scripts_uat_u1_runtime.py` | idem | `HISTÓRICA-CONSERVAR` | Ninguna. |
| `scripts_uat_u2_runtime.py` | idem | `HISTÓRICA-CONSERVAR` | Ninguna. |
| `scripts_uat_u3_u8_runtime.py` | idem | `HISTÓRICA-CONSERVAR` | Ninguna. |
| `scripts_uat_u6_u7_runtime.py` | idem | `HISTÓRICA-CONSERVAR` | Ninguna. |
| `scripts_e2e_f01_retry.mjs` | idem | `HISTÓRICA-CONSERVAR` | Ninguna. |
| `scripts_e2e_r153.py` | idem | `HISTÓRICA-CONSERVAR` | Ninguna. |
| `scripts_e2e_r153_cleanup.py` | idem | `HISTÓRICA-CONSERVAR` | Ninguna. |
| 167 archivos bajo `audit/` | evidencia y certificaciones de misiones anteriores | `HISTÓRICA-CONSERVAR` | Ninguna; **no se borra** ninguna evidencia histórica. |
| `audit/ga-uat-breeder-production-s1-hatchery-s2/RETEST_BREEDER_PRODUCTION_S1.md` y `audit/ga-uat-breeder-production-s1-hatchery-s2/RETEST_HATCHERY_S2.md` | paquetes de retest que aún citan el dominio antiguo | `OPERATIVA-OBSOLETA-ACTUALIZADA` (por **otra** delegación, que los actualiza a la URL nueva) | **No los toca esta delegación**; el cambio corresponde a la delegación de retest. |
| `audit/ga-owner-domain-decisions-sec04-uat-enablement-05/verify_uat_public.sh` | verificador del diagnóstico del dominio antiguo | `HISTÓRICA-CONSERVAR` (evidencia del diagnóstico anterior) | Ninguna; **nótese que acepta el host como argumento** (`verify_uat_public.sh <host> [sha_esperado]`), por lo que es reutilizable con el host vigente sin editar el archivo. |
| `audit/ga-owner-domain-decisions-sec04-uat-enablement-05/ORDEN_DE_INTERVENCION_UAT.md` | orden de intervención del diagnóstico anterior | `HISTÓRICA-CONSERVAR` (evidencia del diagnóstico anterior) | Ninguna; la orden **ya no describe** el ambiente vigente. |

```text
SUSTITUCIONES_GLOBALES = NO   (ninguna; no se hizo reemplazo masivo de host)
ARCHIVOS_EDITADOS_FUERA_DE_ESTA_CARPETA = 0
```

---

## 5. Qué cambia respecto del diagnóstico anterior

1. **El diagnóstico anterior describía el dominio antiguo.** Los diagnósticos de
   `audit/ga-owner-domain-decisions-sec04-uat-enablement-05/` (UAT caído, NPM sin *Proxy Host*, alerta TLS 112, y la propia
   `ORDEN_DE_INTERVENCION_UAT.md`) se referían a **`avicola.globaldv.net`** y **NO describen el ambiente vigente**. Se
   **conservan como evidencia histórica**, sin borrarlos ni reescribirlos.
2. **El host antiguo es hoy irrelevante para el ambiente vigente.** `avicola.globaldv.net` resuelve a `84.247.161.106` y
   **rechaza TLS con `tlsv1 unrecognized name`** (no tiene host configurado). Ese fallo **no afecta** al ambiente vigente,
   servido en `avicola.soluciones-innova.net`.
3. **El ambiente vigente responde y tiene TLS válido.** DNS resuelve a IPs de Cloudflare; TLS valida sin `-k`
   (`ssl_verify_result=0`); `GET /login` devuelve **200** por **HTTP/2** sin redirecciones; la SPA React sirve `index.html`
   titulado «Global Avícola». Detalle completo en `RUNTIME_VERIFICATION.md`.
4. **No se pidió ni se pide reparación sobre `avicola.globaldv.net`.** La propietaria **corrigió la URL**, no pidió arreglar el
   host antiguo. Esta misión no ejecuta ninguna acción de DNS, TLS, proxy ni contenedor sobre ese host ni sobre el vigente.

```text
DIAGNOSTICO_ANTERIOR_DESCRIBE_EL_AMBIENTE_VIGENTE = NO
DIAGNOSTICO_ANTERIOR_SE_CONSERVA = YES   (evidencia histórica, sin borrar)
REPARACION_PEDIDA_SOBRE_GLOBALDV = NO
REPARACION_EJECUTADA = NO
```

---

## 6. Compuerta de identificación

```text
ENVIRONMENT_IDENTIFIED = YES
ENVIRONMENT = UAT
BASIS = prueba 1 (SHA de develop, no de main) + prueba 2 (backend environment "development") + prueba 3 (build posterior al push de 029fcee, imagen :dev por push a develop, nunca :latest)
NOT_PROVEN_DIRECTLY = DOCKER_IMAGE_TAG · BACKEND_SERVICE · FRONTEND_SERVICE · ORIGIN_IP   (sin SSH ni acceso al administrador de contenedores; origen tras Cloudflare)
CONCLUYENTE = YES
```
