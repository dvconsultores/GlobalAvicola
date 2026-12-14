# Decisiones de Incubadora para aprobación — UAT Sesión 1

**Versión 2** (cierre 02, 14-12-2026). Ninguna decisión nueva está aplicada en el sistema. Ninguna se marca como ratificada sin su aprobación expresa.

## Lo que necesitamos de usted

| Orden | Decisión | Pregunta | Nuestra recomendación | Mientras no decida |
|---|---|---|---|---|
| **1 · urgente** | DEC-08 | ¿La planta incubadora cuenta como ubicación para un lote sin granja ni galpón? | **Sí** | Los lotes de incubadora de la carga inicial **no pueden registrar recepción de huevos ni despacho de pollitos** |
| 2 | DEC-02 | ¿Se deben poder corregir cantidades de huevos ya registradas? | Sí, en una entrega aparte | Anular y registrar de nuevo antes de aprobar |
| 3 | DEC-06 | ¿Todo despacho de pollitos va a una granja propia? ¿Hay ventas a terceros? | Destino obligatorio: granja propia o cliente externo | El destino sigue siendo opcional en la operación |
| 4 | DEC-05 | Si nacen 200, ¿qué son los que no son sanos ni débiles? | Registrar los descartados y entonces exigir que todo cuadre | Se admite sanos + débiles menor que nacidos |
| 5 | DEC-04 | En carga y transferencia, ¿es obligatoria la máquina? ¿Se puede transferir más de lo cargado? | Máquina obligatoria; el tope, según la planta | Máquina opcional y sin tope de transferencia |
| 6 | DEC-03 | En la recepción de huevos, ¿qué datos son obligatorios? | Planta y granja de origen | Solo la cantidad es obligatoria |

`DEC-01` y `DEC-07` no necesitan decisión para seguir: el contrato aprobado ya las resuelve (detalle abajo). Puede revisarlas si quiere cambiarlas.

## Clasificación

| Clase | N.º | Decisiones |
|---|---|---|
| Ya ratificada | 1 | DEC-01 |
| Se resuelve con el contrato aprobado | 1 | DEC-07 |
| Decisión de la propietaria | 2 | DEC-02, DEC-08 |
| Confirmar el proceso con el cliente | 4 | DEC-03, DEC-04, DEC-05, DEC-06 |

## Detalle

### DEC-01 · HAT-S1-05 — Inspección sin lote

| Campo | Valor |
|---|---|
| CURRENT_BEHAVIOR | La inspección de incubadora sin lote nace asignada a la unidad Incubadora y no aparece en «Pendientes por clasificar» |
| APPROVED_SOURCE | `OD-10.c` (la bandeja es para registros cuya línea **no se puede saber**) y `R-221` (`AC-R221-03`: la inspección nace con unidad `hatchery`) |
| BUSINESS_RISK | Bajo. «Sin lote» no es «sin unidad de negocio» |
| OPTION_A | Mantener |
| OPTION_B | Mostrarla además en pendientes hasta asignar lote |
| RECOMMENDED_OPTION | A |
| REASONING | La línea se conoce con seguridad; B duplica la clasificación |
| OWNER_APPROVAL_REQUIRED | No |
| STATUS | ALREADY_RATIFIED |

### DEC-02 · HAT-S1-11 — Corrección de cantidades

| Campo | Valor |
|---|---|
| CURRENT_BEHAVIOR | Aves y alimento: corregibles, con motivo, registro del valor original y revalidación de saldos (aves). Huevos cargados, clasificados y transferidos: no corregibles |
| APPROVED_SOURCE | `GA-REM-005` (cantidades inmutables tras el alta) y SPEC 015 (excepción de aves y alimento) |
| BUSINESS_RISK | Corregir huevos sin revalidar en cadena puede dejar saldos imposibles (carga, fosa, transferencia, nacimiento) |
| OPTION_A | Especificación propia que habilite la corrección de huevos por tipo de evento, con revalidación de saldos posteriores, aprobación y rechazo de saldos imposibles |
| OPTION_B | Mantener: anular y registrar de nuevo |
| RECOMMENDED_OPTION | A, como entrega separada |
| REASONING | La petición del informe contradice la regla vigente; la protección añadida a las aves no sirve para huevos sin diseño propio. El evento original nunca se borra |
| OWNER_APPROVAL_REQUIRED | Sí |
| STATUS | OWNER_DECISION_REQUIRED |

### DEC-03 · HAT-S1-14 — Datos obligatorios de la recepción

| Campo | Valor |
|---|---|
| CURRENT_BEHAVIOR | Obligatoria solo la cantidad recibida (mayor que cero) |
| APPROVED_SOURCE | `docs/02 §3.7.1` enumera lote y granja de origen, fechas, cantidad, diferencias y condición; no dice cuáles son obligatorios |
| BUSINESS_RISK | Sin origen se pierde trazabilidad; exigir la orden cuando no existe bloquea la operación |
| OPTION_A | Exigir planta y granja de origen; orden de despacho solo si siempre existe |
| OPTION_B | Mantener solo la cantidad |
| RECOMMENDED_OPTION | A |
| REASONING | Planta y origen son lo mínimo para rastrear; la orden depende del documento disponible |
| OWNER_APPROVAL_REQUIRED | Sí, tras confirmar el proceso |
| STATUS | REQUIRES_CLIENT_PROCESS_CONFIRMATION |

### DEC-04 · HAT-S1-16 y 18 — Máquinas y transferencia

| Campo | Valor |
|---|---|
| CURRENT_BEHAVIOR | Máquina y días opcionales. La carga no supera lo disponible (`BR-03`). La transferencia exige cantidad mayor que cero, sin tope contra lo cargado |
| APPROVED_SOURCE | `docs/02 §3.7.2` y `§3.7.4` enumeran incubadora y nacedora entre los campos; no fijan obligatoriedad ni tope |
| BUSINESS_RISK | Sin máquina no hay trazabilidad por equipo; un tope mal definido impide registrar lo que ocurre en planta |
| OPTION_A | Incubadora obligatoria en la carga y nacedora en la transferencia; tope tras confirmar el proceso |
| OPTION_B | Mantener opcionales |
| RECOMMENDED_OPTION | A |
| REASONING | Planta, incubadora y nacedora son cosas distintas; hay que confirmar si existen cargas sin máquina asignada antes de exigirla |
| OWNER_APPROVAL_REQUIRED | Sí, tras confirmar el proceso |
| STATUS | REQUIRES_CLIENT_PROCESS_CONFIRMATION |

### DEC-05 · HAT-S1-19 — Nacidos frente a sanos y débiles

| Campo | Valor |
|---|---|
| CURRENT_BEHAVIOR | Se exige `sanos + débiles ≤ nacidos`. 200 nacidos con 150 sanos y débiles se acepta |
| APPROVED_SOURCE | `BR-21` y `GA-REM-021-C` (la igualdad no se exige: `AOD-23`, abierta). `docs/02 §3.7.5` menciona además «pollitos descartados», que hoy no se registran en el nacimiento |
| BUSINESS_RISK | Exigir igualdad sin la tercera categoría obliga a inflar sanos o débiles |
| OPTION_A | Añadir los descartados al nacimiento y exigir `sanos + débiles + descartados = nacidos` |
| OPTION_B | Mantener `≤` |
| RECOMMENDED_OPTION | A, si el proceso confirma que no hay otra categoría ni clasificación por partes |
| REASONING | La diferencia debe tener nombre antes de obligar a que cuadre |
| OWNER_APPROVAL_REQUIRED | Sí, tras confirmar el proceso |
| STATUS | REQUIRES_CLIENT_PROCESS_CONFIRMATION |

### DEC-06 · HAT-S1-20 — Destino del despacho de pollitos

| Campo | Valor |
|---|---|
| CURRENT_BEHAVIOR | El destino es opcional en la operación de despacho. Es obligatorio en el traspaso de pollitos hacia engorde |
| APPROVED_SOURCE | `OD-10.b` (el destino se declara al crear el despacho, en el flujo que lo requiere, `AC-E03`) y `docs/02 §3.7.6` (salida a granjas de engorde, con granja destino) |
| BUSINESS_RISK | Sin destino se pierde trazabilidad; exigir granja propia impediría registrar salidas a terceros |
| OPTION_A | Destino obligatorio: granja propia o destinatario externo declarado |
| OPTION_B | Destino obligatorio solo como granja propia |
| RECOMMENDED_OPTION | A si hay ventas a terceros; B si no las hay |
| REASONING | Ninguna fuente dice si existen destinatarios externos |
| OWNER_APPROVAL_REQUIRED | Sí, tras confirmar el proceso |
| STATUS | REQUIRES_CLIENT_PROCESS_CONFIRMATION |

### DEC-07 · HAT-S1-17 — Día y planta en ovoscopia

| Campo | Valor |
|---|---|
| CURRENT_BEHAVIOR | Se exige al menos una clase con cantidad. El día es opcional y se guarda. La planta se muestra a partir del lote |
| APPROVED_SOURCE | `docs/02 §3.7.3`: fecha, infértiles, muertos tempranos, tardíos y contaminados. No incluye el día |
| BUSINESS_RISK | Bajo: la fecha del registro ya sitúa la ovoscopia |
| OPTION_A | Mantener el día opcional |
| OPTION_B | Día obligatorio |
| RECOMMENDED_OPTION | A |
| REASONING | El contrato aprobado no lo pide; no se crean categorías que afecten a la fosa pre-carga |
| OWNER_APPROVAL_REQUIRED | No, salvo que quiera cambiarlo |
| STATUS | RESOLVABLE_FROM_APPROVED_CONTRACT |

### DEC-08 · X-04 — Lotes de incubadora sin granja ni galpón

| Campo | Valor |
|---|---|
| CURRENT_BEHAVIOR | **Reproducido.** Un lote de la carga inicial no tiene granja ni galpón: recepción y despacho responden «requiere una granja asignada» y la pantalla no ofrece cómo elegirla. Lo mismo ocurre con un lote manual creado sin ubicación. El resto de la incubación funciona |
| APPROVED_SOURCE | `BR-08` («requieren granja/galpón **cuando aplique**»); `R-194` trata la recepción y el despacho de incubadora como operaciones con ubicación del lote, nunca inventada |
| BUSINESS_RISK | Alto: el proceso de esos lotes no se puede empezar ni terminar desde la interfaz |
| OPTION_A | La planta incubadora del lote cuenta como ubicación y `BR-08` no exige granja ni galpón en esas dos operaciones |
| OPTION_B | Dar a cada lote una granja y galpón que representen la planta (la carga inicial tendría que pedirlos) |
| RECOMMENDED_OPTION | A |
| REASONING | El lote ya declara su planta; B obliga a crear ubicaciones ficticias |
| OWNER_APPROVAL_REQUIRED | Sí |
| STATUS | OWNER_DECISION_REQUIRED |

## Mínimos aplicados en la primera entrega (se pueden revocar en el retest)

Inspección con al menos un dato · recepción con huevos recibidos mayor que cero · clasificación y ovoscopia con al menos una clase · transferencia con cantidad mayor que cero.

## Historial

| Versión | Fecha | Cambio |
|---|---|---|
| 1 | 14-12-2026 | Registro inicial de DEC-01 a DEC-08 (commit `ab9573b`) |
| 2 | 14-12-2026 | Fuentes, opciones y clasificación; DEC-08 reproducida; en DEC-07 la recomendación pasa de «día obligatorio» a mantenerlo opcional porque el contrato aprobado no lo pide |
