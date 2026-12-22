#!/usr/bin/env bash
#
# GA-OWNER-DOMAIN-DECISIONS-SEC04-UAT-ENABLEMENT-05 — comprobación pública del
# ambiente de pruebas `avicola.globaldv.net` desde fuera del servidor.
#
# Uso: verify_uat_public.sh <host> [sha_esperado]
#
#   <host>          nombre del anfitrión SIN esquema (p. ej. avicola.globaldv.net)
#   [sha_esperado]  SHA (7..40 hex) que se cree desplegado, normalmente
#                   `git rev-parse origin/develop` el día de la verificación.
#                   Si se omite, la paridad de despliegue no se comprueba.
#
# Qué es y qué no es esta herramienta:
#   - Es de SOLO LECTURA: consultas GET y lectura del certificado del servidor.
#     No envía credenciales, no autentica, no hace POST, no escribe nada y no
#     imprime cabeceras de autorización ni cookies. No usa `jq`.
#   - NO sustituye a `scripts/verify_runtime_sha.sh`: la paridad de despliegue la
#     decide ese guion. Aquí solo se reenvía su salida tal cual cuando se pasa
#     <sha_esperado>.
#   - NO declara DEPLOYMENT_PARITY=PASS por sí mismo. `UAT_PUBLIC_CHECK` resume
#     únicamente lo observable desde fuera: HTTPS, certificado, frontend y
#     backend, siempre con verificación de certificado activa (nunca `curl -k`).
#
# Salida: una línea `CLAVE=VALOR` por comprobación. Exit 0 si `UAT_PUBLIC_CHECK=PASS`,
# exit 1 en cualquier otro caso, exit 2 si la invocación es incorrecta.

set -uo pipefail

HOST="${1:-}"
EXPECTED_SHA="${2:-}"

if [ -z "$HOST" ]; then
    echo "uso: verify_uat_public.sh <host> [sha_esperado]" >&2
    echo "  <host> sin esquema, p. ej. avicola.globaldv.net" >&2
    exit 2
fi

# El host va sin esquema ni ruta; si llega con ellos se rechaza en vez de adivinar.
case "$HOST" in
    *://* | */*)
        echo "ERROR: pase el nombre del anfitrión sin esquema ni ruta (recibido: '${HOST}')" >&2
        exit 2
        ;;
esac

# `timeout` acota la lectura del certificado, que es la única que no lleva `-m`.
TIMEOUT_CMD=""
if command -v timeout >/dev/null 2>&1; then
    TIMEOUT_CMD="timeout 20"
fi

# Código HTTP de un GET. Devuelve 000 si la petición no llega a completarse.
# Todas las llamadas usan `-m 20` y la verificación de certificado por defecto.
http_code() {
    local code
    code="$(curl -sS -m 20 -o /dev/null -w '%{http_code}' "$1" 2>/dev/null)" || code="000"
    printf '%s' "${code:-000}"
}

# Cuerpo de un GET (vacío si falla). No se imprimen cabeceras.
http_body() {
    curl -sS -m 20 "$1" 2>/dev/null || true
}

# Valor de una clave de texto de un JSON mínimo, sin depender de `jq`.
# Se separa por comas y llaves para que la expresión de `sed` case con un solo
# par clave/valor por línea. Si no está, devuelve cadena vacía.
json_string() {
    local body="$1" key="$2"
    printf '%s' "$body" | tr -d '\n\r' \
        | sed -e 's/[{},]/\n/g' \
        | sed -n 's/.*"'"$key"'"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' \
        | head -n 1
}

# ---------------------------------------------------------------------------
# 1 · DNS
# ---------------------------------------------------------------------------
dns_ip=""
if dns_line="$(getent hosts "$HOST" 2>/dev/null | head -n 1)"; then
    read -r dns_ip _ <<<"$dns_line" || true
fi

if [ -n "$dns_ip" ]; then
    echo "DNS_RESOLVES=${dns_ip}"
else
    echo "DNS_RESOLVES=FAIL"
fi

# ---------------------------------------------------------------------------
# 2 · HTTPS (200 en la raíz, con verificación de certificado activa)
# ---------------------------------------------------------------------------
HTTPS_RESULT="FAIL"
https_code="$(http_code "https://${HOST}/")"
if [ "$https_code" = "200" ]; then
    HTTPS_RESULT="PASS"
fi
echo "HTTPS=${HTTPS_RESULT}"

# ---------------------------------------------------------------------------
# 3 · Certificado: nombre del anfitrión, caducidad y aviso de renovación
# ---------------------------------------------------------------------------
CERT_RESULT="FAIL"
cert_output="$(echo | ${TIMEOUT_CMD} openssl s_client -connect "${HOST}:443" -servername "$HOST" \
    -verify_hostname "$HOST" -verify_return_error 2>&1)"

# Falso positivo conocido: cuando el servidor rechaza el TLS sin presentar
# certificado (alerta 112 «unrecognized name»), `openssl s_client` imprime
# igualmente «Verification: OK» y «Verify return code: 0 (ok)» junto a
# «no peer certificate available». Sin certificado presentado no hay nada que
# verificar, así que primero se exige que el certificado exista.
case "$cert_output" in
    *"no peer certificate available"*) CERT_RESULT="FAIL" ;;
    *"BEGIN CERTIFICATE"*)
        case "$cert_output" in
            *"Verification: OK"*) CERT_RESULT="PASS" ;;
            *"Verify return code: 0 (ok)"*) CERT_RESULT="PASS" ;;
        esac
        ;;
esac
echo "CERTIFICATE_HOSTNAME=${CERT_RESULT}"

cert_not_after="UNKNOWN"
cert_days_left="UNKNOWN"
cert_enddate="$(echo | ${TIMEOUT_CMD} openssl s_client -connect "${HOST}:443" -servername "$HOST" 2>/dev/null \
    | openssl x509 -noout -enddate 2>/dev/null || true)"
cert_not_after="${cert_enddate#notAfter=}"

if [ -n "$cert_not_after" ]; then
    cert_epoch="$(LC_ALL=C date -d "$cert_not_after" +%s 2>/dev/null || true)"
    if [ -n "$cert_epoch" ]; then
        now_epoch="$(date -u +%s)"
        cert_days_left="$(( (cert_epoch - now_epoch) / 86400 ))"
    fi
else
    cert_not_after="UNKNOWN"
fi

echo "CERTIFICATE_NOT_AFTER=${cert_not_after}"
echo "CERTIFICATE_DAYS_LEFT=${cert_days_left}"
if [ "$cert_days_left" != "UNKNOWN" ] && [ "$cert_days_left" -lt 15 ]; then
    echo "CERTIFICATE_RENEWAL_WARNING=YES"
fi

# ---------------------------------------------------------------------------
# 4 · Frontend: /version.json
# ---------------------------------------------------------------------------
FRONTEND_RESULT="UNHEALTHY"
FRONTEND_SHA="UNKNOWN"
fe_url="https://${HOST}/version.json"
fe_code="$(http_code "$fe_url")"
if [ "$fe_code" = "200" ]; then
    fe_body="$(http_body "$fe_url")"
    case "$fe_body" in
        *'"git_sha"'*)
            FRONTEND_RESULT="HEALTHY"
            fe_sha="$(json_string "$fe_body" git_sha)"
            if [ -n "$fe_sha" ]; then
                FRONTEND_SHA="$fe_sha"
            fi
            ;;
    esac
fi
echo "FRONTEND=${FRONTEND_RESULT}"
echo "FRONTEND_GIT_SHA=${FRONTEND_SHA}"

# ---------------------------------------------------------------------------
# 5 · Backend: /api/v1/version
# ---------------------------------------------------------------------------
BACKEND_RESULT="UNHEALTHY"
BACKEND_SHA="UNKNOWN"
BACKEND_ENVIRONMENT="UNKNOWN"
be_url="https://${HOST}/api/v1/version"
be_code="$(http_code "$be_url")"
if [ "$be_code" = "200" ]; then
    be_body="$(http_body "$be_url")"
    case "$be_body" in
        *'"git_sha"'*)
            BACKEND_RESULT="HEALTHY"
            be_sha="$(json_string "$be_body" git_sha)"
            if [ -n "$be_sha" ]; then
                BACKEND_SHA="$be_sha"
            fi
            be_env="$(json_string "$be_body" environment)"
            if [ -n "$be_env" ]; then
                BACKEND_ENVIRONMENT="$be_env"
            fi
            ;;
    esac
fi
echo "BACKEND=${BACKEND_RESULT}"
echo "BACKEND_GIT_SHA=${BACKEND_SHA}"
echo "BACKEND_ENVIRONMENT=${BACKEND_ENVIRONMENT}"

# ---------------------------------------------------------------------------
# 6 · Paridad de despliegue: se delega en scripts/verify_runtime_sha.sh
# ---------------------------------------------------------------------------
VERIFY_SHA_SCRIPT="$(dirname "$0")/../../scripts/verify_runtime_sha.sh"

if [ -n "$EXPECTED_SHA" ]; then
    if [ -f "$VERIFY_SHA_SCRIPT" ]; then
        # La salida del guion se reenvía tal cual; su veredicto no se interpreta aquí.
        parity_output="$(bash "$VERIFY_SHA_SCRIPT" "https://${HOST}" "$EXPECTED_SHA" 2>&1)" || true
        if [ -n "$parity_output" ]; then
            printf '%s\n' "$parity_output"
        fi
    else
        echo "DEPLOYMENT_PARITY=NOT_CHECKED (no se encontró ${VERIFY_SHA_SCRIPT})"
    fi
else
    echo "DEPLOYMENT_PARITY=NOT_CHECKED (sin sha esperado)"
fi

# ---------------------------------------------------------------------------
# Resumen
# ---------------------------------------------------------------------------
if [ "$HTTPS_RESULT" = "PASS" ] \
    && [ "$CERT_RESULT" = "PASS" ] \
    && [ "$FRONTEND_RESULT" = "HEALTHY" ] \
    && [ "$BACKEND_RESULT" = "HEALTHY" ]; then
    echo "UAT_PUBLIC_CHECK=PASS"
    exit 0
fi

echo "UAT_PUBLIC_CHECK=FAIL"
exit 1
