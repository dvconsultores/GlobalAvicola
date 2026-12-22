# Orden de intervención — recuperar el ambiente de pruebas `avicola.globaldv.net`

**Para:** administrador del servidor de pruebas · **Fecha:** 22-12-2026 · **Tarea:** GA-OWNER-DOMAIN-DECISIONS-SEC04-UAT-ENABLEMENT-05 · **Sustituye en lo operativo** a `audit/ga-uat-hatchery-s1-2026-12-08/gate-03/INSTRUCCION_ADMIN_UAT.md` y a la sección 3 de `audit/ga-breeder-hatchery-owner-decisions-uat-recovery-04/UAT_DIAGNOSTICO_Y_RECUPERACION.md` (los puertos y nombres salen de `docker-compose.yml`, `docker-compose.develop.yml` y `frontend/nginx.conf`; no se inventó ninguno).

> **Solo el servidor de pruebas `84.247.161.106`. No toque producción (`avicola.liderpollo.online`, `198.199.71.8`).** No se ejecuta nada de esto desde el repositorio: quien lo ejecuta es usted, con su acceso.

## Situación comprobada (22-12-2026, desde fuera)
El DNS apunta al servidor correcto y el proxy **Nginx Proxy Manager** responde, pero **no tiene entrada (Proxy Host) ni certificado para `avicola.globaldv.net`**: por HTTP muestra su página «host that isn't set up yet» y por HTTPS rechaza el nombre (`unrecognized name`). No se sabe si los contenedores de la aplicación están en marcha; eso solo se ve desde el servidor.

## A. Verificación inicial (solo lectura; anote cada salida)
1. **DNS:** desde fuera, `avicola.globaldv.net` debe resolver a `84.247.161.106`.
2. **Proxy:** identifique el contenedor de Nginx Proxy Manager (`docker ps -a` y busque «proxy» o «npm») y entre a su panel. En *Proxy Hosts* busque `avicola.globaldv.net`; revise también *Redirection Hosts*, *404 Hosts* y *Streams* por si el mismo nombre está **duplicado** o capturado por otra entrada, y en *SSL Certificates* si hay un certificado huérfano o vencido de ese nombre.
3. **Contenedores y redes:** `docker ps -a --filter name=globalavicola --filter name=watchtower --format '{{.Names}} | {{.Status}} | {{.Image}} | {{.Ports}}'`; deben aparecer `globalavicola-backend`, `globalavicola-frontend`, `globalavicola-telegram-bot` y `watchtower-avicola`. Compruebe que backend y frontend están en la red `avicola-network` (puede llevar el prefijo del proyecto compose): `docker network ls` y `docker network inspect <red>`. El frontend reenvía `/api/` al contenedor `backend` puerto 8000 por esa red, por eso **ambos deben estar en la misma red**.
4. **Puertos de destino:** por defecto el frontend publica `3005` (→80 del contenedor) y el backend `8002` (→8000). Si el `.env` define `FRONTEND_PORT` o `BACKEND_PORT`, use esos: lea **solo** esas dos claves (`grep -E '^(FRONTEND|BACKEND)_PORT=' .env`), no muestre el resto del archivo. Confirme con `ss -ltn | grep -E ':(3005|8002)'`.
5. **Salud y versión:** `docker inspect --format '{{.Name}} {{.State.Health.Status}}' globalavicola-backend globalavicola-frontend` (ambos tienen healthcheck); `curl -s http://localhost:<puerto_backend>/api/v1/version` y `curl -s http://localhost:<puerto_frontend>/version.json`. Esperado en el backend: `"environment":"development"`, y el mismo `git_sha` que `/version.json`.
6. **Imagen en uso:** `docker inspect --format '{{.Config.Image}} {{.Image}} {{index .Config.Labels "org.opencontainers.image.revision"}}' globalavicola-backend globalavicola-frontend`. La etiqueta de imagen debe terminar en `:dev`; si termina en `:latest` el servidor está corriendo las imágenes de **producción** (se levantó sin el segundo archivo compose).

## B. Recuperación del proxy
En Nginx Proxy Manager, *Proxy Hosts → Add Proxy Host* (o reactivar la entrada si existía desactivada):

| Campo | Valor |
|---|---|
| Domain Names | `avicola.globaldv.net` |
| Scheme | `http` |
| Forward Hostname / IP | la misma dirección con la que las demás entradas de ese proxy alcanzan los puertos del servidor |
| Forward Port | `3005` (o el `FRONTEND_PORT` del `.env`) |
| Block Common Exploits | activado |
| SSL | *Request a new SSL Certificate* (Let's Encrypt), con *Force SSL* y *HTTP/2* |

- **Una sola entrada.** No cree una regla aparte para `/api`: el frontend ya reenvía `/api/` al backend. Si al adjuntar evidencias de ~10 MB aparece `413` desde el proxy, agregue en *Advanced* `client_max_body_size 12m;` (el frontend admite hasta 12 MB).
- **Certificado:** Let's Encrypt necesita que el puerto 80 llegue al proxy y que el DNS apunte a este servidor (ya lo hace). Al terminar, en *SSL Certificates* anote la fecha de caducidad (unos 90 días) y confirme que el certificado figura como administrado por el proxy, que lo renueva solo; vuelva a mirarla dentro de 60 días.
- **No exponer puertos internos:** el compose publica `8002` (backend) y `3005` (frontend) en el servidor. El proxy solo necesita `3005`. Si el servidor tiene cortafuegos, restrinja `8002` al propio servidor y `3005` al proxy; **no modifique los archivos compose** ni el `.env` sin avisar (es una recomendación de endurecimiento, no parte de esta recuperación).

## C. Verificación (qué debe dar)
Desde una copia actualizada del repositorio, en cualquier máquina con salida a Internet:
`git fetch origin develop` y luego `bash audit/ga-owner-domain-decisions-sec04-uat-enablement-05/verify_uat_public.sh avicola.globaldv.net "$(git rev-parse origin/develop)"`.
Resultado esperado: `HTTPS=PASS`, `CERTIFICATE_HOSTNAME=PASS`, `FRONTEND=HEALTHY`, `BACKEND=HEALTHY`, `UAT_PUBLIC_CHECK=PASS` y `DEPLOYMENT_PARITY=PASS`. **Envíe la salida completa.** El guion no declara la paridad por sí mismo: la decide `scripts/verify_runtime_sha.sh`.

## D. Imágenes: no suponga que publicar `:dev` actualiza el servidor
Cada push a `develop` reconstruye `:dev` (SPEC 017 D-C3, sin filtro de rutas), pero un contenedor solo cambia si se recrea. `docker-compose.yml` incluye `watchtower-avicola` (revisa cada 60 s y solo actualiza contenedores con la etiqueta de Watchtower), pero **depende de que esté en marcha y de que el stack se haya levantado con el segundo archivo**. Compruebe, no asuma:
1. Revisión en uso (paso A6) frente a `git rev-parse origin/develop` y frente a la imagen publicada: `docker pull dvconsultores/globalavicola-backend:dev` y `docker pull dvconsultores/globalavicola-frontend:dev` muestran el digest publicado; compárelo con `docker image inspect <imagen>:dev --format '{{index .RepoDigests 0}}'` del contenedor en uso.
2. Si difiere, o el contenedor está caído, o usa `:latest`, recree **con los dos archivos**: `docker compose -f docker-compose.yml -f docker-compose.develop.yml pull` y luego `docker compose -f docker-compose.yml -f docker-compose.develop.yml up -d`. Con solo `docker-compose.yml` se instalarían las imágenes de producción.
3. Tras recrear, repita A5 y A6: la etiqueta de revisión de ambas imágenes debe coincidir con `origin/develop` en ese momento. El frontend vuelve a resolver el backend por su cuenta, sin reiniciarlo.
4. Si algún push posterior solo cambia documentos o pruebas, el SHA de `:dev` cambia aunque el producto sea idéntico: la comparación contra `origin/develop` debe hacerse el día de la verificación.

## E. Datos: no se borra ni se reconstruye nada
- **Nunca** `docker compose down -v`, `docker volume rm`, `docker system prune --volumes` ni restablecer la base de datos: el volumen `avicola-media` guarda las evidencias adjuntas.
- **Respaldo antes de tocar nada:** los volúmenes de datos de Nginx Proxy Manager antes de editarlo; y **la base de datos de pruebas antes de recrear los contenedores si la imagen cambia**, porque el backend aplica las migraciones pendientes al arrancar (la cabeza actual de migraciones es `i4d5e6f7a8b9` y el ambiente no responde desde el 28-11-2026). Use su procedimiento habitual de respaldo de esa base y confirme que el archivo existe y se puede leer antes de continuar.
- Producción no se toca: ni sus contenedores, ni su base, ni su proxy.

## F. Reversión
Desactivar la entrada recién creada devuelve la situación actual. Cada versión tiene la etiqueta `sha-<7>` en Docker Hub (por ejemplo, `sha-9885c21`) a la que se puede volver; si hubo migraciones, volver atrás exige también restaurar el respaldo de la base.

## G. Qué debe enviarnos
Las salidas de los pasos A1 a A6; la captura o el texto de la entrada creada (sin credenciales); la salida completa del paso C; y la fecha de caducidad del certificado.

## H. Qué se hará después de que UAT responda (responsable: equipo técnico)
1. Confirmar `DEPLOYMENT_PARITY=PASS` con la salida del paso C (no basta con que las imágenes estén publicadas).
2. Comprobar el código servido con pruebas de navegador dirigidas: peso promedio negativo rechazado; selector de máquinas limitado a la planta elegida y selección limpiada al cambiar de planta; un usuario de una empresa no ve ni usa máquinas ni galpones de otra; permisos de maestros; mensajes de error funcionales.
3. Cuentas `qa.*`: **no se rotan de forma automática**. Antes se confirma con la propietaria que la autorización del 14-12-2026 sigue vigente y su alcance (solo el ambiente de pruebas, solo contraseñas), se verifica con el modo de inventario que el procedimiento no crea datos y, si se mantiene, se aplica con gestión segura de secretos, sin contraseñas en documentos ni commits y sin tocar usuarios reales.
4. Entregar a Yolinel el paquete de retest técnico (`RETEST_TECNICO_PARCIAL.md`) y actualizar los paquetes de retest.
5. Conservar las evidencias de cada comprobación en `audit/`.
