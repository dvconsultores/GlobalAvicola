# RUNTIME VERIFICATION — GA-CORRECT-URL-RUNTIME-CERTIFICATION-AND-OWNER-UAT-GATE-06

**Tarea:** `GA-CORRECT-URL-RUNTIME-CERTIFICATION-AND-OWNER-UAT-GATE-06` · **Fecha:** 25-12-2026 · **Proyecto:** Global Avícola ·
**Host verificado:** `avicola.soluciones-innova.net` (URL vigente confirmada por la propietaria) ·
**Modo:** verificaciones de **solo lectura** desde la máquina del equipo técnico, **sin `-k`** y **sin credenciales**.
No se ejecutó ninguna suite, no se desplegó nada y no se modificó ningún archivo de producto ni de infraestructura.

```text
PUBLIC_URL = https://avicola.soluciones-innova.net/login
ENVIRONMENT = UAT
EXPECTED_RUNTIME_SHA = 029fceedd2cf85fd0a39d3673cc920c530c49d5c   (SHA de develop: el ambiente es UAT, no producción)
```

---

## 1. DNS

```text
HOST = avicola.soluciones-innova.net
DNS_A_IPV4 = 104.21.28.130 · 172.67.146.50
DNS_AAAA_IPV6 = 2606:4700:3031::6815:1c82 · 2606:4700:3033::ac43:9232
DNS_PROVEEDOR_OBSERVADO = Cloudflare   (cabecera de respuesta `server: cloudflare`)
ORIGIN_IP_VISIBLE = NO   (el sitio está detrás de Cloudflare; la IP de origen no es visible desde fuera)
DNS = PASS
```

| Comprobación | Medido | Resultado |
|---|---|---|
| Resolución IPv4 | `104.21.28.130`, `172.67.146.50` (rango de Cloudflare) | `PASS` |
| Resolución IPv6 | `2606:4700:3031::6815:1c82`, `2606:4700:3033::ac43:9232` (rango de Cloudflare) | `PASS` |
| Proveedor del borde | cabecera `server: cloudflare` | `PASS` |
| IP de origen | `NOT_PROVEN_DIRECTLY` (oculta tras Cloudflare; sin SSH ni acceso al administrador) | — |

---

## 2. TLS

```text
TLS_CERT_SUBJECT_CN = soluciones-innova.net
TLS_CERT_SAN = *.soluciones-innova.net · soluciones-innova.net   (comodín que cubre el host)
TLS_ISSUER = Let's Encrypt (CN=YE1)
TLS_NOT_BEFORE = 2026-11-27 22:58 UTC
TLS_NOT_AFTER = 2027-02-25 22:58 UTC
TLS_VERIFICACION_SIN_K = ssl_verify_result = 0
TLS = PASS
```

| Comprobación | Medido | Resultado |
|---|---|---|
| Cobertura del nombre del host | SAN comodín `*.soluciones-innova.net` + apex `soluciones-innova.net` | `PASS` |
| Confianza de la cadena | emisor Let's Encrypt; `curl` **sin `-k`** con `ssl_verify_result=0` | `PASS` |
| Vigencia | 27-11-2026 22:58 UTC → 25-02-2027 22:58 UTC (vigente a 25-12-2026) | `PASS` |

---

## 3. HTTPS y página de inicio de sesión

```text
HTTPS = PASS
HTTPS_GET_LOGIN_CODE = 200
HTTPS_PROTOCOL = HTTP/2
HTTPS_REDIRECCIONES = 0
HTTPS_SIN_K = YES   (no se usó -k en ninguna comprobación)
LOGIN_PAGE = PASS
LOGIN_PAGE_CONTENIDO = SPA React que sirve index.html, título «Global Avícola»
HEALTH_PATH_OBSERVADO = /health devuelve el mismo HTML de la SPA con 200 (no es una ruta de API)
SERVED_BY_HEADER = x-served-by: avicola.soluciones-innova.net
SAME_ORIGIN_SPA_Y_API = SI
```

| Comprobación | Medido | Resultado |
|---|---|---|
| `GET /login` | `200`, HTTP/2, sin redirecciones, sin `-k` | `PASS` |
| Contenido de la página | `index.html` de la SPA React, título «Global Avícola» | `PASS` |
| `GET /health` | mismo HTML de la SPA con `200` | Observado (no es ruta de API) |
| Mismo origen para SPA y API | cabecera `x-served-by: avicola.soluciones-innova.net` | `PASS` |

---

## 4. Rutas de versión y sus respuestas

```text
GET https://avicola.soluciones-innova.net/api/v1/version
  -> {"git_sha":"029fceedd2cf85fd0a39d3673cc920c530c49d5c","build_time":"2026-12-25T23:42:55Z","environment":"development"}

GET https://avicola.soluciones-innova.net/version.json
  -> {"git_sha":"029fceedd2cf85fd0a39d3673cc920c530c49d5c","build_time":"2026-12-25T23:43:00Z"}

VERSION_ROUTES_STILL_VALID = YES   (/api/v1/version y /version.json responden ambos)
/api/version         = 404   (no existe; NO es ruta de versión)
/api/v1/health       = 404   (no existe; NO es ruta de versión)
/openapi.json        = HTML de la SPA (la documentación de la API no es pública)
/docs                = HTML de la SPA (la documentación de la API no es pública)
/api/v1/operations      sin token = 401
/api/v1/masters/breeds  sin token = 401
API_DOCS_PUBLICA = NO
API_PROTEGIDA_SIN_TOKEN = YES   (401 en los dos endpoints de control)
```

| Ruta | Medido | Lectura |
|---|---|---|
| `GET /api/v1/version` | `200` · `git_sha 029fcee…`, `build_time 2026-12-25T23:42:55Z`, `environment "development"` | SHA de backend público. Sigue siendo una ruta válida. |
| `GET /version.json` | `200` · `git_sha 029fcee…`, `build_time 2026-12-25T23:43:00Z` | SHA de frontend público. Sigue siendo una ruta válida. |
| `GET /api/version` | `404` | No existe; no debe usarse como ruta de versión. |
| `GET /api/v1/health` | `404` | No existe; no debe usarse como ruta de salud. |
| `GET /openapi.json` | HTML de la SPA | La documentación de la API no es pública. |
| `GET /docs` | HTML de la SPA | La documentación de la API no es pública. |
| `GET /api/v1/operations` (sin token) | `401` | La API exige autenticación. |
| `GET /api/v1/masters/breeds` (sin token) | `401` | La API exige autenticación. |

---

## 5. Guardia de paridad de despliegue

Comando ejecutado contra el host vigente (script `scripts/verify_runtime_sha.sh`):

```text
$ bash scripts/verify_runtime_sha.sh https://avicola.soluciones-innova.net 029fceedd2cf85fd0a39d3673cc920c530c49d5c
BACKEND_RUNTIME_SHA  = 029fceedd2cf85fd0a39d3673cc920c530c49d5c
FRONTEND_RUNTIME_SHA = 029fceedd2cf85fd0a39d3673cc920c530c49d5c
EXPECTED_RUNTIME_SHA = 029fceedd2cf85fd0a39d3673cc920c530c49d5c
DEPLOYMENT_PARITY = PASS
rc = 0
```

**Contra-prueba (esperada en FAIL).** La misma guardia contra el SHA de `main`:

```text
$ bash scripts/verify_runtime_sha.sh https://avicola.soluciones-innova.net 81ef5c795c34d8bea9ea568bed1134c026f66842
DEPLOYMENT_PARITY = FAIL   (backend/ y frontend/ difieren)
MOTIVO = es el resultado ESPERADO: el ambiente NO ejecuta main, ejecuta develop
```

**Contra-prueba sobre producción (otro ambiente, no tocado).**

```text
$ bash scripts/verify_runtime_sha.sh https://avicola.liderpollo.online 81ef5c795c34d8bea9ea568bed1134c026f66842
DEPLOYMENT_PARITY = PASS
```

| Guardia | Host | SHA esperado | Resultado | Lectura |
|---|---|---|---|---|
| Paridad del ambiente vigente | `avicola.soluciones-innova.net` | `029fcee…` (develop) | `PASS` (rc=0) | Backend y frontend públicos ejecutan el mismo SHA que `develop`. |
| Contra-prueba contra `main` | `avicola.soluciones-innova.net` | `81ef5c7…` (main) | `FAIL` (esperado) | Confirma que el ambiente **no** ejecuta `main`. |
| Paridad de producción | `avicola.liderpollo.online` | `81ef5c7…` (main) | `PASS` | Producción sigue en `main`, intacta. |

---

## 6. Contraste con producción

```text
PRODUCTION_URL = https://avicola.liderpollo.online
PRODUCTION_API_VERSION = {"git_sha":"81ef5c795c34d8bea9ea568bed1134c026f66842","build_time":"2026-12-15T20:15:46Z","environment":"production"}
PRODUCTION_SHA_EQUALS_MAIN = YES   (81ef5c7…)
PUBLIC_ENVIRONMENT_VS_PRODUCTION = UAT (develop) frente a producción (main): AMBIENTES DISTINTOS, SEPARADOS POR SHA
```

---

## 7. Valores finales

```text
REMOTE_DEVELOP_SHA = 029fceedd2cf85fd0a39d3673cc920c530c49d5c
REMOTE_MAIN_SHA = 81ef5c795c34d8bea9ea568bed1134c026f66842
PUBLIC_BACKEND_SHA = 029fceedd2cf85fd0a39d3673cc920c530c49d5c    (GET /api/v1/version)
PUBLIC_FRONTEND_SHA = 029fceedd2cf85fd0a39d3673cc920c530c49d5c   (GET /version.json)
EXPECTED_RUNTIME_SHA = 029fceedd2cf85fd0a39d3673cc920c530c49d5c   (= SHA de develop, porque el ambiente es UAT)
DEPLOYMENT_PARITY = PASS
DNS = PASS
TLS = PASS
HTTPS = PASS
LOGIN_PAGE = PASS
```

---

## 8. Nota explícita sobre producción

**No se exigió ni se desplegó `develop` en producción.** El SHA esperado de este ambiente es el de `develop` **porque el
ambiente es UAT**. La contra-prueba en FAIL contra `81ef5c7` en el host público es precisamente la prueba de que ese host
**no** ejecuta `main`. **Producción permanece en `main` (`81ef5c795c34d8bea9ea568bed1134c026f66842`)**, con `environment
"production"` y paridad `PASS` contra el SHA de `main`. No se realizó ningún despliegue, promoción ni cambio de
infraestructura en esta misión.

```text
DEVELOP_DESPLEGADO_EN_PRODUCCION = NO
PRODUCCION_PERMANECE_EN_MAIN = YES
PRODUCCION_SHA = 81ef5c795c34d8bea9ea568bed1134c026f66842
DESPLIEGUES_EJECUTADOS_EN_ESTA_MISION = 0
```
