# Cierre 02 — Incubadora, UAT Sesión 1

`GA-HATCHERY-S1-FUNCTIONAL-UAT-CLOSURE-02` · 14-12-2026 · SPEC 021.

**Resultado: `BLOCKED`** para la certificación en UAT (la dirección de pruebas no responde). El código queda certificado en local.

| Campo | Valor |
|---|---|
| BASELINE_SHA | `ab9573b` (se avanzó a `3aa8a94`, commit ajeno que solo toca `create-pr.sh`) |
| IMPLEMENTATION_SHA | `1ed906e` |
| ORIGIN_MAIN | `f0459ea`, sin cambios |

## 1 · Defectos introducidos por la primera entrega y corregidos

Los halló una revisión independiente del delta `28fdf1f..ab9573b`; cada uno se reprodujo con una prueba en rojo (`RED-backend.log`, `RED-frontend.log`).

| Gravedad | Defecto | Corrección |
|---|---|---|
| Alta | El despacho de huevos de reproductoras mostraba la planta **destino** en la columna «Granja» | Es «de planta» el lote de incubadora o la operación de incubación, no cualquier evento con parámetros |
| Media | La granja elegida en otra operación se guardaba en una operación de incubación | Las operaciones de incubación usan solo la ubicación del lote |
| Media | Tras una respuesta perdida, los datos corregidos se descartaban mostrando «Guardado» | La clave de reintento acompaña al contenido |
| Baja | La incubadora elegida antes viajaba en operaciones de granja (anterior a esta entrega) | Solo viaja en incubación |
| Baja | Cualquier `RIFF` pasaba como WebP; una escritura interrumpida dejaba un archivo a medias | Se comprueban los bytes 8-11 y se borra el archivo |
| Baja | La planta mostrada dependía del orden de las filas de parámetros | Orden determinista |

No corregido, señalado por la revisión y **no reproducido**: **X-07**, una corrección puede vaciar una inspección de incubadora (el mismo hueco existe en la inspección de granja).

**X-08** (observado en `capturas/07`): en un lote de incubadora creado **con granja**, los registros que no declaran planta muestran esa granja y los que la declaran muestran la planta. Cumple la precedencia A1; si se prefiere mostrar siempre la planta, es un cambio de criterio.

## 2 · Lotes de carga inicial (X-04)

`X04_REPRODUCED = YES`, en local, con el circuito real de carga inicial (`test_uat_hatchery_s1_closure.py`).

| Caso | Recepción y despacho | Resto de la incubación |
|---|---|---|
| Lote de carga inicial (sin granja ni galpón) | `400 BR-08` | Opera |
| Lote manual sin ubicación | `400 BR-08` | — |
| Lote manual con granja y galpón | Opera | — |

Clasificación: limitación confirmada del producto que bloquea un proceso; depende de la **falta de ubicación**, no del origen del lote. Su solución requiere `DEC-08`; no se aplica.

## 3 · Adjuntos

| Caso | Local | Ambiente desplegado |
|---|---|---|
| PDF válido se guarda y se descarga | PASS | NOT_RUN |
| Contenido falso se rechaza, sin archivo ni registro | PASS | NOT_RUN |
| Persistencia tras recarga y nuevo ingreso | PASS | NOT_RUN |
| Sin permiso no adjunta ni descarga | PASS | NOT_RUN |
| Otra empresa no accede | PASS | NOT_RUN |

Imagen publicada `sha-3aa8a94`, leída sin ejecutarla (`imagen-sha-3aa8a94.txt`): corre como `avicola` (uid 999) y `/app/media` pertenece a uid 999. Un volumen que ya tenga contenido conserva sus propietarios antiguos. Esto **no** es una validación en ejecución.

**X-05:** la pantalla de Revisión no lista adjuntos. Ningún contrato lo exige y el revisor los abre y descarga desde el detalle en Historial (comprobado en E2E). No es defecto; mostrarlos en Revisión sería una mejora.

## 4 · Permisos del revisor (X-06)

| Campo | Valor |
|---|---|
| REQUIRED_PERMISSION | `review:read` (ver), `review:review` (revisar), `operations:read` (detalle y adjuntos) |
| Roles reales (matriz de las migraciones) | `Supervisor Avícola`: los tres · `Aprobador`: lectura, sin `review:review` |
| Roles de las semillas de prueba | `TEST Aprobador` y `Supervisor Avícola` de prueba carecen de `review:read` |
| Clasificación | Configuración de datos de prueba, no defecto del producto |
| No comprobado | Los permisos asignados en la base de datos de UAT |

## 5 · Ambiente UAT

| Comprobación | Resultado |
|---|---|
| DNS `avicola.globaldv.net` | `84.247.161.106` |
| HTTP 80 | `200`, página por defecto de OpenResty; `/api/v1/version` `404` |
| HTTPS | alerta TLS 112 «unrecognized name», igual que un nombre inexistente |
| `globaldv.net` (misma IP) | `200`, certificado propio |
| Puertos 3005 y 8002 | Sin respuesta desde fuera |
| Imágenes `:dev` en Docker Hub a las 16:40 | iguales a `sha-3aa8a94` |
| Producción | `f0459ea`, sin estos cambios |

Diagnóstico: falta o está desactivada la entrada del dominio en el proxy inverso. El estado de los contenedores **no se pudo determinar**. Los pasos para el administrador están en `PAQUETE_RETEST.md`.

## 6 · Pruebas

| Prueba | Resultado |
|---|---|
| Backend completo | 2195 pasan, 60 omitidas, 0 fallos |
| Frontend completo | 844 pasan, 1 omitida (procedencia de build, no corre si HEAD toca código) |
| TSC / build | OK / OK |
| E2E completa | 248 de 248 |
| Mutación focalizada | 9 de 9 detectadas; árbol restaurado desde `1ed906e`; regresión dirigida posterior 62 backend y 23 frontend |

## 7 · Aviso sobre la promoción a producción

`create-pr.sh` (actualizado en `3aa8a94`) crea el PR `develop → main` y lo **fusiona automáticamente**. Ejecutarlo llevaría a producción esta entrega sin verificación en UAT ni aprobación de la propietaria. No se ejecutó.

## 8 · Compuertas pendientes

UAT en línea y paridad de SHA · verificación visual pública · adjuntos en el contenedor desplegado · permisos reales en UAT · decisiones `DEC-02` a `DEC-06` y `DEC-08` · retest.

`OWNER_UAT_READY = NO` · `OWNER_ACCEPTED = NO` · sin PR, sin cambios en `main`, sin despliegue en producción.
