# Restablecer el ambiente de pruebas `avicola.globaldv.net`

**Servidor:** `84.247.161.106` · **Fecha del diagnóstico:** 14-12-2026 · **Urgencia:** bloquea la segunda revisión funcional de Incubadora.

No toque producción (`avicola.liderpollo.online`, otro servidor).

## ROOT_CAUSE

El proxy del servidor es **Nginx Proxy Manager** y **no tiene activa una entrada para `avicola.globaldv.net`**:

- por HTTP responde su página por defecto («you're trying to access a host that isn't set up yet»);
- por HTTPS rechaza la conexión (`tlsv1 unrecognized name`), así que tampoco hay certificado cargado para ese nombre;
- el DNS es correcto y `globaldv.net`, en la misma IP, funciona.

**No sabemos** por qué desapareció la entrada (la última respuesta correcta que tenemos registrada es del 28-11) ni si los contenedores de la aplicación están funcionando. El paso 1 lo aclara.

## AFFECTED_SERVICE

Entrada del dominio en Nginx Proxy Manager y su certificado. Posiblemente, además, los contenedores `globalavicola-frontend`, `globalavicola-backend`, `globalavicola-telegram-bot` y `watchtower-avicola`.

## REQUIRED_ACTION

### 1 · Mirar antes de cambiar nada (solo lectura)

```bash
docker ps -a --filter name=globalavicola --filter name=watchtower --format '{{.Names}} | {{.Status}} | {{.Image}} | {{.Ports}}'
curl -s http://localhost:8002/api/v1/version
curl -s http://localhost:3005/version.json
```

`3005` y `8002` son los puertos por defecto de `docker-compose.yml`; si el `.env` del servidor define `FRONTEND_PORT` o `BACKEND_PORT`, use esos. **Anote las respuestas.**

### 2 · Respaldar

- Los volúmenes de datos de Nginx Proxy Manager, antes de editarlo.
- La base de datos de pruebas, **solo si** la versión del paso 1 es anterior a `28fa481` o no responde: el backend aplica las migraciones pendientes al arrancar.

### 3 · Recrear la entrada en Nginx Proxy Manager

En *Proxy Hosts*, busque `avicola.globaldv.net`. Si existe y está desactivada, actívela. Si no existe, créela:

| Campo | Valor |
|---|---|
| Domain Names | `avicola.globaldv.net` |
| Scheme | `http` |
| Forward Hostname | la misma dirección con la que las demás entradas de ese proxy alcanzan los puertos del servidor |
| Forward Port | `3005` (o `FRONTEND_PORT`) |
| SSL | certificado nuevo de Let's Encrypt, con *Force SSL* |

Basta **una** entrada: el frontend ya reenvía `/api/` al backend y admite adjuntos de hasta 12 MB.

### 4 · Actualizar los contenedores, si hace falta

Solo si el paso 1 muestra contenedores caídos o una versión distinta de la de `develop`. En la carpeta donde están los archivos compose:

```bash
docker compose -f docker-compose.yml -f docker-compose.develop.yml pull
docker compose -f docker-compose.yml -f docker-compose.develop.yml up -d
```

**Use siempre los dos archivos.** Con `docker-compose.yml` solo se instalarían las imágenes `:latest`, que son las de producción.

### 5 · Solo si al adjuntar aparece «el almacenamiento no está disponible»

```bash
docker compose -f docker-compose.yml -f docker-compose.develop.yml exec -u root backend chown -R avicola:avicola /app/media
```

## EXPECTED_CONFIGURATION

- Imágenes `dvconsultores/globalavicola-backend:dev` y `dvconsultores/globalavicola-frontend:dev` (el bot usa la del backend).
- `/api/v1/version` responde `"environment":"development"` y el mismo `git_sha` que `/version.json`.
- Ese `git_sha` es el último commit de `develop`, con el código certificado en `d4c3544`.

## VALIDATION_COMMANDS

Desde una copia actualizada del repositorio:

```bash
git fetch origin develop
scripts/verify_runtime_sha.sh https://avicola.globaldv.net "$(git rev-parse origin/develop)"
```

Debe terminar en `DEPLOYMENT_PARITY=PASS`. Envíe esa salida completa.

## ROLLBACK_CONSIDERATIONS

- **Proxy:** desactivar la entrada recién creada devuelve la situación actual.
- **Aplicación:** cada versión tiene una etiqueta `sha-<7>` en Docker Hub a la que se puede volver. Si hubo migraciones, volver atrás exige también restaurar la base.
- **Nunca** ejecute `docker compose down -v`: borra el volumen de adjuntos.

## Además, para poder certificar

Confirme que en el ambiente de pruebas existen:

1. un usuario operador de Incubadora y otro revisor (con permiso `review:read`) para la persona que prueba;
2. un lote de incubadora creado **con granja y galpón**.
