# Ambiente UAT `avicola.globaldv.net` — diagnóstico y recuperación

**Fecha:** 22-12-2026 · **Tarea:** GA-BREEDER-HATCHERY-OWNER-DECISIONS-AND-UAT-RECOVERY-04 · **Estado:** `UAT_INFRASTRUCTURE = FAILED` · **Acción requerida del administrador:** SÍ

No se tuvo acceso autorizado al servidor de UAT; no se intentó conectarse ni buscar credenciales. Todo lo siguiente sale de sondeos públicos de solo lectura (evidencia: `U1-sondeo-uat.txt`) y del registro público de imágenes. **No se modificó producción ni UAT.**

## 1. Diagnóstico (hechos demostrados)

| Capa | Resultado | Conclusión |
|---|---|---|
| DNS | `avicola.globaldv.net` → `84.247.161.106`; la raíz `globaldv.net` resuelve a la misma IP y responde 200 | **No es DNS.** |
| Puerto 80 con el nombre de UAT | HTTP 200 de OpenResty con la página «Congratulations! You've successfully started the Nginx Proxy Manager… you're trying to access a host that isn't set up yet»; `/api/v1/version` → 404 | El proxy está vivo y **no tiene un Proxy Host para este nombre**. |
| Puerto 443 con SNI `avicola.globaldv.net` | Alerta TLS 112 `unrecognized name`; sin certificado | El servidor TLS no tiene ni entrada ni certificado para el nombre. Con cualquier otro SNI (incluso sin SNI) ocurre lo mismo. |
| Puertos 22 / 80 / 443 / 8080 / 8443 | 22, 80, 443 y 8443 abiertos; 8080 sin respuesta en 10 s | Servidor en línea; no se inspeccionó más. |
| Producción `avicola.liderpollo.online` (otro servidor, `198.199.71.8`) | Sirve `81ef5c7` (build 2026-12-15), `environment: production` | **No se tocó.** Es `main`, sin las correcciones de `develop`. |

**Causa raíz (demostrada):** en el servidor `84.247.161.106` el proxy **Nginx Proxy Manager no tiene activa la entrada (Proxy Host) de `avicola.globaldv.net`** ni su certificado. Es la misma situación diagnosticada el 14-12-2026 (`audit/ga-uat-hatchery-s1-2026-12-08/gate-03/INSTRUCCION_ADMIN_UAT.md`); no ha cambiado en 8 días. **No se sabe** por qué desapareció la entrada ni si los contenedores de la aplicación están funcionando: eso solo se ve desde el servidor.

No se atribuye a DNS, ni a un certificado caducado, ni a un servidor TLS equivocado: el proxy correcto responde, pero no conoce el nombre.

## 2. Artefactos publicados (lo que UAT debe ejecutar)

Verificado en el registro público de imágenes, leyendo la etiqueta OCI de cada imagen:

| Imagen | Etiqueta `:dev` | Etiqueta `sha-ab35aeb` | Revisión declarada |
|---|---|---|---|
| `dvconsultores/globalavicola-backend` | digest `e180b51d19b9…` | mismo digest | `org.opencontainers.image.revision = ab35aeb4ed2cf4e82d251a5d66b6c1f848a6c0ae` |
| `dvconsultores/globalavicola-frontend` | digest `b9a3b8f0d243…` | mismo digest | `org.opencontainers.image.revision = ab35aeb4ed2cf4e82d251a5d66b6c1f848a6c0ae` |

`ORIGIN_DEVELOP_SHA = ab35aeb4…` coincide con la revisión de **ambas** imágenes `:dev`: la paridad del **artefacto** está demostrada (verificado el 22-12-2026 a las 13:07 UTC). El flujo de publicación **no tiene filtro de rutas** (SPEC 017 D-C3): cada push a `develop` reconstruye `:dev` con el SHA de ese commit; por eso, al publicar los commits de pruebas y documentación de esta tarea, `:dev` pasó de `9885c211…` a `ab35aeb4…`. **El código de producto es idéntico** (los commits `fc65d1f` y `ab35aeb` solo agregan pruebas y documentación); la imagen anterior sigue disponible con la etiqueta `sha-9885c21`. La paridad del **ambiente** (`UAT_BACKEND_SHA`, `UAT_FRONTEND_SHA`) **no se puede demostrar** mientras el ambiente no responda. El SHA esperado es siempre el de `origin/develop` en el momento de la verificación.

## 3. Instrucción exacta para el administrador (actualiza la del 14-12-2026)

**Servidor:** `84.247.161.106` · **No toque producción** (`avicola.liderpollo.online`, otro servidor).

**1 · Mirar antes de cambiar nada (solo lectura)**

```bash
docker ps -a --filter name=globalavicola --filter name=watchtower --format '{{.Names}} | {{.Status}} | {{.Image}} | {{.Ports}}'
curl -s http://localhost:8002/api/v1/version
curl -s http://localhost:3005/version.json
```

`3005` y `8002` son los puertos por defecto de `docker-compose.yml`; si el `.env` del servidor define `FRONTEND_PORT` o `BACKEND_PORT`, use esos. Anote las respuestas. Esperado: `"environment":"development"` y el mismo `git_sha` en ambos, igual al de `origin/develop` (al 22-12-2026, `ab35aeb4…`; el código de producto es el mismo que el de `9885c211…`).

**2 · Respaldar:** los volúmenes de datos de Nginx Proxy Manager antes de editarlo; y la base de pruebas solo si la versión del paso 1 es anterior a `28fa481` o no responde (el backend aplica migraciones pendientes al arrancar).

**3 · Recrear la entrada en Nginx Proxy Manager** (Proxy Hosts → buscar `avicola.globaldv.net`; si existe y está desactivada, activarla; si no, crearla):

| Campo | Valor |
|---|---|
| Domain Names | `avicola.globaldv.net` |
| Scheme | `http` |
| Forward Hostname | la misma dirección con la que las demás entradas de ese proxy alcanzan los puertos del servidor |
| Forward Port | `3005` (o `FRONTEND_PORT`) |
| SSL | certificado nuevo de Let's Encrypt, con *Force SSL* |

Basta **una** entrada: el frontend reenvía `/api/` al backend y admite adjuntos de hasta 12 MB.

**4 · Actualizar contenedores, solo si el paso 1 muestra caídos o una versión distinta de la de `origin/develop`:**

```bash
docker compose -f docker-compose.yml -f docker-compose.develop.yml pull
docker compose -f docker-compose.yml -f docker-compose.develop.yml up -d
```

**Use siempre los dos archivos** (con solo `docker-compose.yml` se instalarían las imágenes `:latest`, que son las de producción).

**5 · Solo si al adjuntar aparece «el almacenamiento no está disponible»:** `docker compose -f docker-compose.yml -f docker-compose.develop.yml exec -u root backend chown -R avicola:avicola /app/media`.

**Reversión:** desactivar la entrada recién creada devuelve la situación actual; cada versión tiene una etiqueta `sha-<7>` en Docker Hub; **nunca** ejecute `docker compose down -v` (borra el volumen de adjuntos).

**Qué debe enviarnos:** las salidas del paso 1 y, desde una copia actualizada del repositorio, la salida completa de `scripts/verify_runtime_sha.sh https://avicola.globaldv.net "$(git rev-parse origin/develop)"`, que debe terminar en `DEPLOYMENT_PARITY=PASS`.

## 4. Qué se hará cuando UAT responda (en este orden)

1. `scripts/verify_runtime_sha.sh https://avicola.globaldv.net <SHA de develop>` → debe dar `DEPLOYMENT_PARITY=PASS` para backend y frontend. **La respuesta del endpoint de versión no basta**: el paso 2 comprueba contenido.
2. Verificación de contenido real: peso promedio negativo rechazado (y `NaN`/infinito con error funcional, no 500); selector de máquina limitado a la planta elegida y limpiado al cambiar de planta; un usuario de una empresa no ve ni usa máquinas o galpones de otra; mensajes de error funcionales.
3. Cuentas `qa.*` (ver sección 5).
4. Entrega del paquete de retest técnico a Yolinel (`RETEST_TECNICO_PARCIAL.md`).

## 5. Cuentas de prueba `qa.*` — no se ejecutó la rotación

La usuaria autorizó el 14-12-2026 restablecer las contraseñas `qa.*` en la **base de pruebas de UAT** cuando UAT volviera a responder (solo contraseñas; comprobar antes que el procedimiento no crea datos; no cubre producción). Condiciones de este mandato no cumplidas hoy: **UAT no funciona** y no se puede confirmar que la cobertura (ambiente y cuentas exactas) siga vigente sin consultar a la usuaria. **No se rotó nada y no se tocó ningún usuario.** Cuando UAT responda, antes de ejecutarlo se (a) confirma la vigencia, (b) se verifica con el modo de inventario que el procedimiento no crearía datos, (c) se rotan únicamente las cuentas `qa.*` autorizadas, (d) sin imprimir contraseñas ni incluirlas en Git, logs o reportes. Esa rotación no se usa para ampliar permisos de negocio.
