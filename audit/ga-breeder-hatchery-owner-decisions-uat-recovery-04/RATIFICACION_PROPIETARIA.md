# Decisiones para ratificación de la propietaria
## Reproductoras–Producción S1 e Incubadora S2

**Fecha:** 22-12-2026 · **Tarea:** GA-BREEDER-HATCHERY-OWNER-DECISIONS-AND-UAT-RECOVERY-04 · **Base:** `develop` `9885c21` (más pruebas `fc65d1f`)

> **Ninguna decisión de este documento está ratificada ni implementada.** Cada regla es una *recomendación* del equipo técnico para que usted la apruebe, la modifique o la rechace. Una recomendación no es una aprobación. Una observación de Yolinel Cortez es un hecho reportado, no una regla nueva del negocio. No se hace ningún cambio de código ni de base de datos hasta su respuesta.

### Cómo responder

Para cada decisión marque **Aprobar**, **Modificar** (indicando el cambio) o **Rechazar**. Con sus respuestas se prepara una especificación por grupo de dependencias (al final de este documento) y se implementa con pruebas. Donde dice «confirmar con el cliente» se nombra el hecho exacto que debe comprobar Yolinel o Maira; no se presume su respuesta.

### Resumen ejecutivo (9 decisiones)

| Decisión | Hallazgos | Regla recomendada (una línea) | ¿Cambia la base de datos? | ¿Confirmar con el cliente? | Su respuesta |
|---|---|---|---|---|---|
| **DEC-08** | HAT-S2-01 | La planta incubadora es la ubicación del lote de incubadora; no se pide granja ni galpón | Sí: una columna opcional nueva en lotes | Sí | ☐ Aprobar ☐ Modificar ☐ Rechazar |
| **DEC-13** | HAT-S2-02 | Un evento nuevo de un lote con planta debe ser de esa planta; si la contradice se rechaza | Usa la misma columna de DEC-08 | Sí | ☐ Aprobar ☐ Modificar ☐ Rechazar |
| **DEC-02** | HAT-S2-03 | Corregir cantidades de huevos con el mecanismo gobernado que ya existe para aves, sin reescribir el evento original y rechazando saldos imposibles | No en la primera fase | Sí | ☐ Aprobar ☐ Modificar ☐ Rechazar |
| **DEC-04** | HAT-S2-04, HAT-S2-06 | Máquina obligatoria en carga (incubadora) y transferencia (nacedora) para registros **nuevos**, de la planta elegida | No | Sí | ☐ Aprobar ☐ Modificar ☐ Rechazar |
| **DEC-06** | HAT-S2-07 | Todo despacho nuevo de pollitos lleva destino identificable: granja propia o destinatario externo catalogado | No para granja propia; sí (catálogo) si hay ventas a terceros | Sí | ☐ Aprobar ☐ Modificar ☐ Rechazar |
| **DEC-09** | RP-S1-01 | No se acepta una recolección sin ninguna cantidad; un cero declarado es distinto de un dato ausente | No | Sí | ☐ Aprobar ☐ Modificar ☐ Rechazar |
| **DEC-10** | RP-S1-02 | Todo despacho nuevo de huevos tiene destino identificable por tipo; el transporte es obligatorio solo cuando el huevo sale hacia la planta incubadora | Sí, comparte la columna de DEC-11 | Sí | ☐ Aprobar ☐ Modificar ☐ Rechazar |
| **DEC-11** | RP-S1-03 | «Incubadora destino» pasa a ser «Planta incubadora destino» y lista plantas, no máquinas | Sí: una columna opcional nueva | No | ☐ Aprobar ☐ Modificar ☐ Rechazar |
| **DEC-12** | RP-S1-04, RP-S1-05A | Un solo validador y un solo componente para la inspección de transporte; un formulario vacío no cuenta como inspección | No | Sí | ☐ Aprobar ☐ Modificar ☐ Rechazar |

### Lo que NO se vuelve a abrir

`RP-S1-05B` (peso promedio negativo) y `HAT-S2-05` (máquinas filtradas por planta) están corregidos y certificados en `develop`. No dependen de ninguna decisión de este documento.

### Decisiones relacionadas que siguen abiertas de la sesión anterior (no forman parte de las nueve)

`DEC-03` (datos obligatorios de la recepción de huevos), `DEC-05` (nacidos frente a sanos y débiles) y el tope de transferencia de `DEC-04` siguen pendientes tal como figuran en `audit/ga-uat-hatchery-s1-2026-12-08/DECISIONES_PENDIENTES.md`.

---

## Fichas por decisión

### DEC-08 y DEC-13 — La planta como ubicación del lote de incubadora (HAT-S2-01 y HAT-S2-02)

**Se deciden juntas.** Son dos caras del mismo problema: dónde está un lote de incubadora y qué ocurre si un evento dice otra cosa.

- **Hoy.** El lote de incubadora no tiene planta propia. Los lotes cargados con la plantilla de Incubadora nacen sin granja ni galpón y solo su «apertura» menciona la planta; por eso la recepción de huevos y el despacho de pollitos responden «requiere una granja asignada» (reproducido en la prueba X-04). Además, dos eventos del mismo lote pueden registrarse en plantas distintas sin aviso, y la pantalla muestra unas veces la planta y otras la granja del lote.
- **Regla recomendada.** (1) Un lote de incubadora tiene una planta. (2) Para ese lote la planta cuenta como ubicación: no se pide granja ni galpón en la recepción de huevos ni en el despacho de pollitos. (3) Todo evento nuevo de un lote con planta debe ser de esa planta: si la contradice se rechaza con un mensaje claro; si no la indica, se usa la del lote. (4) Los lotes de incubadora nuevos se crean eligiendo la planta. (5) Los lotes antiguos sin planta siguen funcionando como hoy hasta que una persona autorizada les asigne su planta; no se adivina, salvo en los lotes de carga inicial, cuya planta ya consta en su apertura.
- **Alternativas.** *B)* Mantener la granja obligatoria y crear una granja que «represente» cada planta: obliga a datos ficticios y contamina los listados por granja. *C)* Deducir la planta de la apertura o del primer evento sin tocar la base de datos: no sirve para lotes manuales, un primer evento sin planta no fija nada y no permite filtrar los lotes por planta.
- **Riesgo.** Lotes que ya tienen eventos en dos plantas: quedarían marcados para revisión; no se reescriben.
- **Datos antiguos.** Siguen legibles; la pantalla conserva el orden actual de visualización.
- **Cambio en la base de datos.** Sí, aditivo: una columna opcional «planta» en lotes con su enlace a plantas, rellenada desde la apertura en los lotes de carga inicial. Reversible mientras esté vacía.
- **Qué hay que confirmar con el cliente.** (a) Si un lote de incubadora puede pasar de una planta a otra o repartirse entre dos. (b) Cuántos lotes de incubadora creados a mano usan una granja que «representa» la planta (se responde con una consulta a la base de producción; el repositorio no la contiene).

### DEC-02 — Corrección de cantidades de huevos (HAT-S2-03)

- **Hoy.** Las cantidades de huevos no se pueden editar (regla GA-REM-005). Para aves y alimento sí existe una corrección gobernada. El reverso interno está bloqueado para todo lo de huevos e incubación, y los saldos de huevos no saben restar un reverso. Lo único corregible en huevos es la fosa PRE-CARGA de la apertura, por otro procedimiento.
- **Regla recomendada, por fases.** *Fase 1:* extender el mecanismo de corrección que ya existe (motivo y tipo obligatorios, valor original y corregido guardados, auditoría, permiso propio, revisión por otra persona; nunca borra ni reescribe el evento original) a las cantidades de recolección, despacho de huevos, recepción, carga y clasificación/ovoscopia de eventos **aún no aprobados**. El sistema recalcula los saldos posteriores y rechaza la corrección si dejaría un saldo negativo o contradijera una operación posterior. Lo ya aprobado se anula y se registra de nuevo, como hoy. *Fase 2, solo si hace falta y como especificación aparte:* reverso con compensación para eventos aprobados.
- **Alternativas.** *A)* Mantener todo inmutable (anular y rehacer). *C)* Edición libre: desaconsejada, deja saldos imposibles sin rastro.
- **Riesgo.** Los lotes de trazabilidad de huevos guardan copias congeladas de las cantidades y no se recalculan: hay que decidir si la corrección las actualiza o las marca. La transferencia a nacedora hoy no tiene validación de saldo.
- **Datos antiguos.** Intactos; las correcciones nuevas se registran aparte.
- **Cambio en la base de datos.** Ninguno en la fase 1.
- **Qué hay que confirmar con el cliente.** Qué correcciones de huevos ocurren de verdad, quién las autoriza y a partir de qué diferencia debe intervenir un segundo aprobador (hoy no existe umbral; la propuesta de partida es que toda corrección de huevos pase por la revisión ordinaria de otro usuario).

### DEC-04 — Máquina obligatoria en carga y transferencia (HAT-S2-04 y HAT-S2-06)

- **Hoy.** La carga a incubadora y la transferencia a nacedora se guardan sin máquina. Si se informa una máquina, solo se comprueba que sea de la planta cuando también se informa la planta.
- **Regla recomendada.** Para los registros **nuevos**: la carga exige incubadora y la transferencia exige nacedora, y la máquina debe ser de la planta del evento (si el evento no indica planta se toma la de la máquina). No se aplica de forma retroactiva ni a la carga inicial histórica: los eventos y aperturas anteriores sin máquina siguen legibles y editables sin exigirla. Se mantiene el filtro de máquinas por planta ya corregido.
- **Alternativas.** *A)* Dejarla opcional (actual). *C)* Obligatoria solo si la planta tiene máquinas activas en el maestro.
- **Riesgo.** Una planta sin máquinas cargadas en el maestro no podría registrar cargas: habría que cargarlas antes. Muchos datos de prueba actuales crean cargas sin máquina y deberán actualizarse.
- **Excepciones analizadas.** Carga inicial histórica y registros heredados: se conservan sin máquina. «Máquina no identificada» y regularizaciones administrativas: no se admiten en silencio; si el proceso real las necesita, la propietaria debe definirlas con su justificación.
- **Cambio en la base de datos.** Ninguno.
- **Qué hay que confirmar con el cliente.** Si todas las plantas tienen sus máquinas cargadas en el sistema y si en la práctica existen cargas o transferencias sin máquina asignada.

### DEC-06 — Destino del despacho de pollitos (HAT-S2-07)

- **Hoy.** El destino (granja) es opcional en el despacho de pollitos. No existe maestro de clientes ni de destinos externos. La trazabilidad automática hacia la granja de engorde solo se crea si hay destino. El despacho exige además granja y galpón de origen (se resuelve con DEC-08).
- **Regla recomendada.** Todo despacho nuevo lleva un destino identificable: **granja propia** o **destinatario externo catalogado**. Sin granja genérica y sin datos ficticios. *Fase 1 (sin cambio de base de datos):* destino obligatorio como granja propia. *Fase 2:* si hay ventas a terceros, un catálogo pequeño de destinatarios externos autorizados.
- **Alternativas.** *A)* Opcional (actual). *B)* Obligatorio solo como granja propia: correcto únicamente si no hay ventas a terceros.
- **Riesgo.** Si hay terceros y solo se acepta granja propia, esas salidas no se podrían registrar.
- **Datos antiguos.** Los despachos anteriores sin destino siguen legibles.
- **Verificado.** Hoy el sistema no genera guías, documentos ni certificados del despacho; solo permite adjuntar evidencias. Eso no cambia con esta decisión.
- **Qué hay que confirmar con el cliente.** Si existen ventas de pollitos a terceros y, de existir, quién es el destinatario y cómo se identifica.

### DEC-09 — Recolección de huevos (RP-S1-01)

- **Hoy.** Una recolección se guarda aunque no tenga ninguna cantidad, o con ceros. El servidor no lo valida; el formulario descarta las filas con cantidad cero. El reporte de postura no distingue un día sin registro de un día en cero.
- **Tres situaciones distintas.** *Sin dato:* no se informó ninguna cantidad. *Cero conocido:* se declaró explícitamente que no hubo producción. *Recolección positiva:* al menos un tipo de huevo con cantidad mayor que cero. «Desconocido» nunca se convierte en cero.
- **Regla recomendada.** No se acepta una recolección **sin dato**. La recolección positiva es siempre válida. El **cero conocido** se acepta como declaración explícita únicamente si el cliente confirma que sus jornadas sin producción son un evento legítimo; si no lo son, se exige al menos una cantidad mayor que cero. La parte común a ambos casos —rechazar la recolección vacía— puede aprobarse ya.
- **Alternativas.** *A)* Permitir vacío (actual). *B)* Exigir siempre al menos una cantidad mayor que cero.
- **Riesgo.** Obligar a una cantidad positiva puede empujar a inventar datos cuando hubo una jornada sin producción.
- **Datos antiguos.** Las recolecciones vacías anteriores quedan legibles. No cambia el inventario: una recolección vacía no suma nada.
- **Cambio en la base de datos.** Ninguno.
- **Qué hay que confirmar con el cliente.** Si en las granjas se registran jornadas con producción cero (no hay evidencia escrita en el repositorio de que existan).

### DEC-10 — Despacho de huevos: destino y transporte (RP-S1-02)

- **Hoy.** Destino y transporte son opcionales. El formulario solo ofrece «Incubadora destino» y el transporte; no existe el concepto de tipo de destino. El despacho **no** crea ninguna recepción automática en Incubadora: la recepción se registra a mano.
- **Regla recomendada.** Todo despacho nuevo de huevos tiene un destino identificable y según su tipo: **planta incubadora** (usa el maestro de plantas de DEC-11) o **centro de clasificación** (la entidad real se confirma con el cliente). El **transporte es obligatorio cuando el huevo sale hacia la planta incubadora**; para otros destinos depende del movimiento real. No se agrega una recepción automática en Incubadora, porque esa integración entre unidades no está ratificada.
- **Alternativas.** *A)* Todo opcional (actual). *C)* Todo obligatorio sin distinguir el tipo de movimiento.
- **Riesgo.** Destinos no previstos. El emparejamiento automático actual entre despacho y recepción usa la granja destino y debe seguir funcionando para los datos anteriores.
- **Cambio en la base de datos.** Comparte la columna de DEC-11; no requiere otra.
- **Qué hay que confirmar con el cliente.** Qué es exactamente el «centro de clasificación» (¿una granja, una planta, un lugar dentro de la misma granja?) y si el huevo viaja en transporte hasta él.

### DEC-11 — Planta incubadora destino (RP-S1-03)

- **Hoy.** El campo «Incubadora destino» muestra **máquinas** (incubadoras) y guarda la máquina elegida; no existe un campo para la planta destino de un despacho de huevos. Los registros anteriores hechos desde el formulario pueden tener guardado el identificador de una máquina.
- **Regla recomendada.** El campo pasa a llamarse **Planta incubadora destino** y lista las plantas de la empresa. Se guarda en una columna propia, con integridad referencial. Los registros anteriores se leen deduciendo la planta de la máquina que tenían guardada, sin transformarlos de forma masiva. Durante la transición el servidor acepta ambos formatos.
- **Alternativa.** *A)* Guardarlo como dato libre sin enlace a plantas: no cambia la base de datos, pero pierde integridad y no se puede filtrar ni auditar.
- **Riesgo.** Versiones antiguas del formulario abiertas en navegadores durante el despliegue.
- **Cambio en la base de datos.** Sí, aditivo: una columna opcional en los eventos, con enlace a plantas, sin relleno masivo. Reversión: se elimina la columna; si ya tiene datos, el retroceso se detiene hasta decidir qué hacer con ellos.
- **Qué hay que confirmar con el cliente.** Nada del proceso. Es un hecho comprobable en la base real: cuántos despachos de huevos tienen guardada una máquina (el repositorio no lo contiene).

### DEC-12 — Inspección de transporte (RP-S1-04 y RP-S1-05A)

- **Hoy.** La inspección se guarda como datos libres sin validación; el mismo bloque está repetido en la salida de aves y en el despacho de huevos, y existe un tercer formulario separado de «Inspección de transporte». No hay estado de la inspección, vigencia ni permiso propio. El transporte es opcional en la salida de aves (decisión SPEC 015 D3).
- **Regla recomendada, transversal.** Una sola definición de los seis parámetros existentes (estado de jaulas, densidad, temperatura, ventilación, higiene y duración) y **un solo validador** para salida de aves y despacho de huevos. Cuando hay transporte y se completa la inspección, debe traer **al menos un parámetro con un valor válido** (con sus rangos: por ejemplo, temperatura entre 0 y 50 °C); un formulario vacío no cuenta como inspección. **Ningún campo se vuelve obligatorio** hasta que la propietaria indique cuáles exige el procedimiento real. Quién la registró y cuándo queda en la auditoría ya existente.
- **Alternativas.** *A)* Sin cambios. *C)* Todos los campos obligatorios: no hay sustento de dominio.
- **Riesgo.** Inventar campos obligatorios que el procedimiento real no pide.
- **Datos antiguos.** Intactos.
- **Cambio en la base de datos.** Ninguno.
- **Qué hay que confirmar con el cliente.** El formato físico o procedimiento de inspección: qué parámetros son obligatorios, para qué tipos de transporte y si la inspección caduca.

## Orden de implementación si usted aprueba

Agrupado por dependencias, para no repetir trabajo ni crear reglas contradictorias:

| Grupo | Contenido | Base de datos | Depende de |
|---|---|---|---|
| 1 | DEC-12 (inspección), DEC-09 (rechazar recolección vacía) y DEC-04 (máquina obligatoria) | Sin cambios | Nada |
| 2 | DEC-08 y DEC-13 (planta del lote y conflicto planta/lote) | Una columna opcional en lotes | Grupo 1 para DEC-04 |
| 3 | DEC-11 y después DEC-10 (planta destino de huevos y destino/transporte) | Una columna opcional en eventos | Nada; DEC-10 depende de DEC-11 |
| 4 | DEC-06 (destino del despacho de pollitos), fase 1 | Sin cambios (catálogo externo, solo si hay terceros) | Grupo 2, porque hoy el despacho exige granja de origen |
| 5 | DEC-02 fase 1 (corrección de cantidades de huevos) | Sin cambios | Grupos 1 a 3, porque cambian los validadores de saldo |

Cada grupo tendrá su especificación, pruebas, regresión completa, mutaciones y certificación, y se publicará en `develop` sin tocar `main` ni producción.

## Hallazgos de seguridad que requieren su atención (nuevos)

- **DEC-14 (propuesta nueva): razas.** La tabla de razas no tiene empresa propia y su línea genética es opcional. El aislamiento por empresa que se corrigió en máquinas y galpones **no alcanza a las razas**: cualquier usuario con permiso de maestros puede listarlas, editarlas o desactivarlas aunque cuelguen de una línea genética de otra empresa. La documentación del propio repositorio se contradice (las clasifica como globales y como de empresa a la vez). **Recomendación:** que la propietaria decida si la raza es un catálogo compartido de plataforma (solo lectura para las empresas) o propio de cada empresa (hereda la empresa de su línea genética); después se corrige con pruebas. No se ha tocado nada.
- **Observación menor.** Al crear un lote con una granja de otra empresa el sistema responde «prohibido», mientras que con una granja inexistente deja pasar la validación: permite distinguir lo ajeno de lo inexistente. Se corrige junto con el siguiente grupo que toque lotes.

## Qué ocurre después de su respuesta

Las decisiones aprobadas se registran como `RATIFIED` con la fecha y su respuesta literal; las modificadas se ajustan y se vuelven a presentar; las rechazadas se cierran. Hasta entonces `OWNER_UAT_READY` permanece en **NO** para los recorridos que dependen de estas reglas.
