# Retest técnico parcial para Yolinel — Reproductoras–Producción S1 e Incubadora S2

**Fecha:** 22-12-2026 · **Estado del paquete:** `TECHNICAL_RETEST_READY = NO` hoy · `FULL_FUNCTIONAL_RETEST_READY = NO`

> **No entregar todavía.** Este paquete solo se entrega cuando el ambiente de pruebas `avicola.globaldv.net` responda con el mismo código de `develop` (`DEPLOYMENT_PARITY=PASS`) y se haya verificado su contenido (ver `UAT_DIAGNOSTICO_Y_RECUPERACION.md`). **La producción (`avicola.liderpollo.online`) sirve `81ef5c7` y no tiene estas correcciones:** probarlas allí daría un falso negativo.

## 1. Clasificación de los 13 hallazgos

| Hallazgo | Clase | Qué se le pide a Yolinel |
|---|---|---|
| RP-S1-05B (peso promedio negativo) | **FIXED_AND_VERIFIED** (local; falta confirmar en UAT) | Probar los pasos de la sección 2 |
| HAT-S2-05 (máquinas por planta) | **FIXED_AND_VERIFIED** (local; falta confirmar en UAT) | Probar los pasos de la sección 3 |
| RP-S1-01 recolección vacía | **PENDING_DOMAIN_DECISION** (DEC-09) | Nada: no aceptar ni rechazar todavía |
| RP-S1-02 destino y transporte del despacho de huevos | **PENDING_DOMAIN_DECISION** (DEC-10) | Nada |
| RP-S1-03 «Incubadora destino» muestra máquinas | **PENDING_DOMAIN_DECISION** (DEC-11) | Nada |
| RP-S1-04 y RP-S1-05A inspección de transporte | **PENDING_DOMAIN_DECISION** (DEC-12) | Nada; opcional: describir el formato físico real de la inspección |
| HAT-S2-01 y HAT-S2-02 ubicación y planta del lote | **PENDING_DOMAIN_DECISION** (DEC-08 y DEC-13) | Nada |
| HAT-S2-03 corrección de cantidades de huevos | **PENDING_DOMAIN_DECISION** (DEC-02) | Nada |
| HAT-S2-04 y HAT-S2-06 máquina obligatoria | **PENDING_DOMAIN_DECISION** (DEC-04) | Nada |
| HAT-S2-07 destino del despacho de pollitos | **PENDING_DOMAIN_DECISION** (DEC-06) | Nada |

**EXPECTED_BEHAVIOR (comportamiento vigente, no es un defecto nuevo):** hoy el despacho de huevos **no** crea una recepción automática en Incubadora; la recepción se registra a mano. Esa integración entre unidades no está ratificada (se trata en DEC-10).

**BLOCKED:** toda prueba en UAT está bloqueada hasta que el administrador restablezca el ambiente. Ninguna de las dos sesiones puede declararse íntegramente lista mientras sigan abiertas las decisiones anteriores, porque afectan su recorrido.

## 2. RP-S1-05B — Peso promedio no negativo

Ruta: Reproductoras → Producción → Nuevo registro con peso promedio (por ejemplo, recolección de huevos o salida de aves).

1. Escriba **-1** en «peso promedio» y guarde. **Esperado:** no se guarda y aparece «El peso promedio no puede ser negativo.»
2. Escriba **0**. **Esperado:** se acepta (cero conocido).
3. Deje el campo **vacío**. **Esperado:** se acepta (peso desconocido; no se guarda como cero).
4. Escriba un valor positivo, por ejemplo **2,5**. **Esperado:** se acepta.
5. Si el campo admite texto: escriba letras o un valor no numérico. **Esperado:** «El peso promedio debe ser un número.» y no se guarda.

## 3. HAT-S2-05 — Máquinas de la planta elegida

Ruta: Incubadora → Nueva operación → Carga a incubadora; luego Transferencia a nacedora.

1. Elija la **planta A**. **Esperado:** el selector de incubadora (o de nacedora, en la transferencia) lista **solo** las máquinas de la planta A.
2. Elija una máquina y **cambie a la planta B**. **Esperado:** la máquina elegida se **borra** si no pertenece a la planta B, y el selector muestra solo las de B.
3. Antes de elegir planta el selector muestra todas las máquinas de su empresa: es intencional (todavía no hay criterio de filtro).
4. Las máquinas que no tienen planta asignada no aparecen al elegir una planta.
5. **Fuera de este retest:** el selector «Incubadora destino» del despacho de huevos **no** se filtra y sigue mostrando máquinas; se corrige con DEC-11.

## 4. Aislamiento entre empresas (equipo técnico, con dos empresas de prueba)

No lo realiza Yolinel. Cuando existan dos empresas de prueba en UAT, el equipo técnico repite las comprobaciones de `CERTIFICACION_AISLAMIENTO_MAESTROS.md` con cuentas `qa.*` autorizadas: una empresa no ve máquinas ni galpones de la otra en listas, búsqueda ni detalle, y no puede usarlos al crear una operación.

## 5. Cómo reportar

Para cada paso, indicar: paso, resultado (cumple / no cumple), texto exacto del mensaje y captura de pantalla. Un paso que no cumple se registra como `PREVIOUS_FIX_REGRESSED` y reabre el hallazgo.
