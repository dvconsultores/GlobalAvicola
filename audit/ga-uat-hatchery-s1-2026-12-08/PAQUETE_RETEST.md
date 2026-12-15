# Incubadora — segunda revisión (Yolinel)

**Ambiente de pruebas:** https://avicola.globaldv.net
**Versión prevista:** el código certificado en `d4c3544`. El identificador exacto que sirva el ambiente se anota aquí cuando se verifique: _pendiente_.
**Alcance:** las 16 correcciones de su primera sesión.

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
| P10 | 05 | Registre una inspección de incubadora sin lote | No aparece en «Pendientes de clasificar»; es lo esperado |

El adjunto se ve en el detalle del registro (Historial), no en la pantalla de Revisión.

Use las direcciones y usuarios del ambiente de **pruebas**, no los de `avicola.liderpollo.online`.

## Lo que todavía no está definido

No anote esto como error: falta una decisión.

| Decisión | Qué no va a encontrar todavía |
|---|---|
| DEC-08 | **Recepción de huevos y despacho de pollitos en lotes de la carga inicial.** El sistema pide una granja que esos lotes no tienen. Use un lote con granja y galpón |
| DEC-02 | Corregir cantidades de huevos ya registradas |
| DEC-03 | Más datos obligatorios en la recepción, además de la cantidad |
| DEC-04 | Máquina obligatoria o tope en la transferencia |
| DEC-05 | Que nacidos deba ser igual a sanos más débiles |
| DEC-06 | Destino obligatorio en el despacho de pollitos |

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

Los pasos están en `gate-03/INSTRUCCION_ADMIN_UAT.md`.
