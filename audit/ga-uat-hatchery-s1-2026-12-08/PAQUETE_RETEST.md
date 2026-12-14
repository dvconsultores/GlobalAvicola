# Incubadora — segunda revisión (Yolinel)

**Ambiente de pruebas:** https://avicola.globaldv.net
**Versión:** la que contiene `1ed906e` o una posterior de `develop`.

> **Todavía no puede empezar.** La dirección de pruebas no está respondiendo. El administrador debe restablecerla y confirmar la versión. Las correcciones **tampoco están** en `avicola.liderpollo.online`.

## Qué revisar cuando esté disponible

Anote en cada punto: ✅ bien · ❌ mal (con captura) · ❓ duda. Son 10 pruebas; no hace falta repetir el informe completo.

| Prueba | Hallazgos | Qué hacer | Qué debe ver |
|---|---|---|---|
| P1 | 01, 02, 21 | Abra **Lotes** y el reporte de un lote de incubadora (PDF y Excel) | El nombre de la planta, con «Granja / Incubadora» y «Galpón / Máquina» |
| P2 | 03, 04 | En **Historial** filtre por Incubadora, abra un registro y pulse **Volver**; luego entre desde el menú | Solo incubadora; al volver se conserva el filtro; desde el menú empieza vacío |
| P3 | 06, 07, 09 | Registre una clasificación y una carga eligiendo la incubadora; abra el detalle | La planta y la incubadora que eligió |
| P4 | 08 | En el detalle de un registro adjunte un PDF, salga, vuelva a entrar y descárguelo | Se guarda y se descarga. Un archivo que no sea de verdad un PDF o una imagen se rechaza |
| P5 | 08, 10 | Con la persona que revisa, abra el registro en **Revisión** y el adjunto desde **Historial** | Planta, máquina y cantidades en Revisión; el adjunto en el detalle |
| P6 | 12 | Mire una clasificación en detalle y en revisión | Las clases de huevo en español |
| P7 | 13, 14, 15, 17, 18 | Intente guardar vacíos: inspección, recepción, clasificación, ovoscopia y transferencia | No se guardan y el mensaje dice qué falta |
| P8 | 11 | Intente corregir un despacho de pollitos a más de lo nacido | Se rechaza y explica por qué |
| P9 | Nuevo | En **Reproductoras**, registre un despacho de huevos con incubadora destino | La columna **Granja** muestra su granja, no la planta de destino |
| P10 | 05 | Registre una inspección de incubadora sin lote | No aparece en «Pendientes por clasificar»; es lo esperado |

El adjunto se ve en el detalle del registro (Historial), no en la pantalla de Revisión.

**Lo que todavía no se puede probar:** recepción de huevos y despacho de pollitos en lotes que vienen de la **carga inicial**. El sistema pide una granja que esos lotes no tienen. Depende de la decisión 1 (`DEC-08`). Para probar el recorrido completo use un lote creado con granja y galpón.

## Estado de los 21 hallazgos

| Hallazgo | Resultado | Nota |
|---|---|---|
| HAT-S1-01 | BLOQUEADO_POR_INFRAESTRUCTURA | Corregido, sin verificar en pruebas |
| HAT-S1-02 | BLOQUEADO_POR_INFRAESTRUCTURA | Corregido, sin verificar en pruebas |
| HAT-S1-03 | BLOQUEADO_POR_INFRAESTRUCTURA | Corregido, sin verificar en pruebas |
| HAT-S1-04 | BLOQUEADO_POR_INFRAESTRUCTURA | Corregido, sin verificar en pruebas |
| HAT-S1-05 | COMPORTAMIENTO_ESPERADO | Regla ya ratificada |
| HAT-S1-06 | BLOQUEADO_POR_INFRAESTRUCTURA | Corregido, sin verificar en pruebas |
| HAT-S1-07 | BLOQUEADO_POR_INFRAESTRUCTURA | Corregido, sin verificar en pruebas |
| HAT-S1-08 | BLOQUEADO_POR_INFRAESTRUCTURA | Corregido; falta probar en el servidor |
| HAT-S1-09 | BLOQUEADO_POR_INFRAESTRUCTURA | Corregido, sin verificar en pruebas |
| HAT-S1-10 | BLOQUEADO_POR_INFRAESTRUCTURA | Corregido, sin verificar en pruebas |
| HAT-S1-11 | PENDIENTE_DECISION_FUNCIONAL | Corregir huevos: decisión 2. La corrección de aves ya está protegida |
| HAT-S1-12 | BLOQUEADO_POR_INFRAESTRUCTURA | Corregido, sin verificar en pruebas |
| HAT-S1-13 | BLOQUEADO_POR_INFRAESTRUCTURA | Corregido, sin verificar en pruebas |
| HAT-S1-14 | BLOQUEADO_POR_INFRAESTRUCTURA | Cantidad corregida; otros datos: decisión 6 |
| HAT-S1-15 | BLOQUEADO_POR_INFRAESTRUCTURA | Corregido, sin verificar en pruebas |
| HAT-S1-16 | PENDIENTE_DECISION_FUNCIONAL | Decisión 5 |
| HAT-S1-17 | BLOQUEADO_POR_INFRAESTRUCTURA | Corregido; el día sigue opcional |
| HAT-S1-18 | BLOQUEADO_POR_INFRAESTRUCTURA | Cantidad corregida; máquina y tope: decisión 5 |
| HAT-S1-19 | PENDIENTE_DECISION_FUNCIONAL | Decisión 4 |
| HAT-S1-20 | PENDIENTE_DECISION_FUNCIONAL | Decisión 3 |
| HAT-S1-21 | BLOQUEADO_POR_INFRAESTRUCTURA | Corregido, sin verificar en pruebas |

**Total:** 16 corregidos en espera de verificación, 1 comportamiento esperado, 4 pendientes de decisión.

Las decisiones, con nuestra recomendación para cada una, están en `DECISIONES_PENDIENTES.md`.

## Capturas de referencia

Son de una copia local de prueba, **no** del ambiente de pruebas: carpeta `cierre-02/capturas/`.

## Para el administrador

1. `avicola.globaldv.net` responde por HTTP con la página por defecto del proxy y rechaza HTTPS con «unrecognized name»: falta (o está desactivada) la entrada de ese dominio en el proxy inverso, y con ella su certificado. `globaldv.net`, en la misma IP, funciona.
2. Recrear la entrada del dominio con su certificado, apuntando al contenedor del frontend (puerto 3005 del servidor según `docker-compose.yml`).
3. En el servidor, actualizar a las imágenes `:dev`: `docker compose -f docker-compose.yml -f docker-compose.develop.yml pull && docker compose -f docker-compose.yml -f docker-compose.develop.yml up -d`
4. Comprobar la versión: `scripts/verify_runtime_sha.sh https://avicola.globaldv.net <SHA de develop>`
5. Si al adjuntar aparece «el almacenamiento no está disponible», el volumen conserva permisos antiguos: ejecutar una vez `docker compose exec -u root backend chown -R avicola:avicola /app/media`.

Riesgos: el paso 3 reinicia los servicios de pruebas; el paso 5 cambia propietarios solo dentro del volumen de adjuntos. Ninguno toca producción.
