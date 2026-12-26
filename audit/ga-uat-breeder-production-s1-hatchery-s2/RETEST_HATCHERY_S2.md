# Re-prueba — Incubadora, Sesión 2 (prueba hecha el 16-12-2026)

| | |
|---|---|
| **URL de prueba** | https://avicola.soluciones-innova.net/login |
| **Ambiente** | Pruebas (UAT) |
| **Versión desplegada** | `029fcee` (compilación del 25-12-2026, 23:42 UTC) |
| **Fecha de este documento** | 25-12-2026 |

**No use producción para esta prueba.** La dirección de producción es otra y tiene una versión anterior de la aplicación: lo que vea allí no sirve para esta re-prueba.

> La dirección de pruebas anterior **ya no es válida**. Use solo la URL de arriba.

## Antes de empezar

- **Requisito previo: las claves de prueba todavía NO están entregadas ni probadas.** Son cuentas de prueba internas que entrega el administrador por un canal seguro (no se escriben en este documento). **El equipo técnico avisará cuando las claves estén entregadas y probadas**; hasta entonces no empiece la re-prueba.
- **Los datos de prueba de esas cuentas aún no están verificados** (lotes, granjas, plantas, máquinas). Si un dato falta o no le parece el adecuado, anótelo; no lo cree ni lo modifique usted.
- **Si algo no coincide con lo esperado, no lo corrija: anótelo** y envíelo junto con su captura.
- Las reglas que se indican aplican **solo a registros nuevos**: los registros que ya existían no se reescriben. Por eso, cree un registro nuevo en cada prueba.
- **Catálogos de plataforma (aviso):** las razas y las fases productivas son catálogos de la plataforma y no se editan desde la empresa. Si ve un catálogo de razas **sin botones de crear o editar, es lo esperado**.
- **Aislamiento entre empresas:** lo comprueba el equipo técnico con dos empresas de prueba. Usted no necesita probarlo.

## Qué se corrigió y puede re-probar

### HAT-S2-05 — Máquinas de la planta elegida (ya corregido en la sesión anterior)

Pasos:
1. Entre a «Gestión Avícola → Incubadora» y abra «Carga de Incubación».
2. Elija la Incubadora (Planta) A.
3. Abra la lista «Incubadora (máquina)»: deben aparecer solo las máquinas de la planta A.
4. Elija una máquina y luego cambie a la planta B: la máquina elegida debe quedar vacía y la lista debe mostrar solo las máquinas de la planta B.
5. Repita lo mismo en «Transferencia a Nacedora», con la lista de nacedoras.
6. Sin elegir planta, la lista muestra las máquinas con el nombre de su planta al lado.

Resultado esperado:
- La lista de máquinas se filtra por la planta elegida y se limpia al cambiar de planta.
- Sin planta elegida, cada máquina aparece acompañada del nombre de su planta.
- Si aparece una máquina de otra planta o de otra empresa, anótelo como hallazgo.

Evidencia a devolver: captura de la lista filtrada por la planta A, de la lista tras cambiar a la planta B y de la lista sin planta elegida.

### HAT-S2-01 — La planta incubadora es la ubicación del lote de incubadora

Pasos:
1. Entre a «Gestión Avícola → Lotes» y cree un lote de tipo Incubadora.
2. En «Planta incubadora» elija una planta. Deje granja, galpón y área sin elegir.
3. Presione Guardar.
4. Abra el detalle del lote guardado y revise la fila «Planta incubadora».
5. Cree un lote de otra unidad (por ejemplo Reproductora) y revise si aparece el campo «Planta incubadora».

Resultado esperado:
- Paso 3: el lote de incubadora **guarda** con su planta y sin necesidad de elegir granja ni galpón (antes el formulario los pedía).
- Paso 4: el detalle muestra la planta incubadora del lote.
- Paso 5: en un lote que no es de incubadora el campo «Planta incubadora» **no** aparece. (Si se intentara asignar una planta a un lote que no es de incubadora, el sistema lo rechaza con «La planta solo puede asignarse a un lote de incubadora»; no necesita probarlo.)
- Un lote de incubadora anterior, que no tiene planta, se sigue viendo bien: en su detalle aparece el selector «Planta incubadora» con el botón «Asignar planta» para que una persona autorizada se la asigne.

Evidencia a devolver: captura del formulario del lote de incubadora con «Planta incubadora» elegida y la granja/galpón vacíos, captura del detalle del lote y captura del formulario de un lote de otra unidad.

### HAT-S2-02 — Dos recepciones de la misma planta muestran el mismo origen

Pasos:
1. Entre a «Gestión Avícola → Lotes», abra un lote de incubadora y revise su «Planta incubadora». Si no tiene, asígnela con el selector y el botón «Asignar planta».
2. Entre a «Gestión Avícola → Incubadora» y abra «Recepción de Huevos (Incubadora)». Registre una recepción de huevos fértiles sobre ese lote indicando su planta; guarde.
3. Registre una **segunda** recepción sobre el mismo lote y la misma planta; guarde.
4. Abra el detalle de cada una de las dos recepciones y revise el origen que muestra cada una.
5. Intente una tercera recepción sobre ese mismo lote indicando **otra** planta; guarde.

Resultado esperado:
- Paso 4: las dos recepciones muestran el **mismo** origen, la planta incubadora (antes una mostraba la planta y la otra la granja del lote).
- Paso 5: el sistema **no guarda** y muestra «La planta del evento no coincide con la planta del lote».
- Si en el detalle de un lote antiguo aparece el aviso «Revisar la planta: el lote tiene eventos en otra planta», es un aviso de revisión: no se reescribió ningún dato.

Evidencia a devolver: captura del origen que muestra cada una de las dos recepciones y captura del mensaje del paso 5.

### HAT-S2-03 — Corregir la cantidad de huevos de una recolección no aprobada

Pasos:
1. Cree una «Recolección de Huevos» nueva que quede **pendiente de revisión** (no aprobada).
2. Entre a «Revisión → Pendientes», abra ese evento y presione «Corregir».
3. En «Campo a corregir» elija una fila de huevos, por ejemplo «Cantidad de huevos · fila 1 (Fértil)».
4. Escriba el «Valor Corregido», elija el «Tipo de Corrección», escriba el «Motivo de la corrección» y presione «Guardar Corrección».
5. Vuelva al detalle del evento y abra «Historial de Correcciones».
6. Repita el intento en un evento de otro tipo que esté pendiente (por ejemplo un «Despacho de Huevos») y revise qué campos ofrece «Campo a corregir».

Resultado esperado:
- Paso 4: guarda y muestra «Corrección guardada exitosamente». El evento vuelve al ciclo de revisión (queda corregido y pendiente de que **otra** persona lo apruebe).
- Paso 5: el historial conserva el **valor anterior** y el **valor nuevo**, con el tipo y el motivo de la corrección.
- Paso 6: en un despacho de huevos, una recepción en incubadora o una carga, la cantidad de huevos **no** aparece como campo corregible. (Si se intentara por otro medio, el sistema lo rechaza con «La corrección de la cantidad de huevos solo se admite en la recolección de huevos».)
- Solo se corrige la **cantidad**; el tipo de huevo de la fila no se corrige. El motivo es obligatorio y debe tener al menos 5 caracteres.
- Si la cantidad corregida dejara el saldo de huevos del lote en negativo, el sistema no guarda y avisa de que ya hay despachos que dependen de esos huevos.
- Corregir exige el permiso de correcciones y que **otra** persona apruebe. Si su cuenta no ve el botón «Corregir», anótelo.
- Una recolección **ya aprobada** no se puede corregir: eso espera decisión del Propietario (ver la tabla siguiente).

Evidencia a devolver: captura de «Campo a corregir» con la fila de huevos, captura del mensaje de guardado, captura del historial con el valor anterior y el nuevo, y captura de un evento de otro tipo sin la cantidad de huevos entre los campos.

### HAT-S2-04 — Carga de incubación: la máquina incubadora es obligatoria

Pasos:
1. Entre a «Gestión Avícola → Incubadora» y abra «Carga de Incubación». Elija el lote y escriba la cantidad de huevos a cargar.
2. Deje «Incubadora» sin elegir y presione Guardar.
3. Elija una incubadora y presione Guardar.
4. Cree una carga nueva: elija solo la incubadora (sin elegir planta) y guarde.

Resultado esperado:
- Paso 2: el sistema **no guarda** y muestra «Seleccione la incubadora de la planta para registrar la carga de incubación». El campo aparece marcado como obligatorio («Incubadora *»).
- Paso 3: guarda.
- Paso 4: guarda: si no elige la planta, la planta se toma de la máquina elegida.
- Una incubadora no vale como nacedora ni al revés.
- La regla aplica **solo a registros nuevos**: las cargas que ya existían sin máquina se siguen viendo y editando.
- Aviso: una planta sin incubadoras cargadas en el maestro no podrá registrar cargas; si le falta alguna máquina, avise al administrador.

Evidencia a devolver: captura del mensaje del paso 2, captura del campo marcado como obligatorio y confirmación de que la carga con incubadora se guardó.

### HAT-S2-06 — Transferencia a nacedora: la máquina nacedora es obligatoria

Pasos:
1. Entre a «Gestión Avícola → Incubadora» y abra «Transferencia a Nacedora». Elija el lote y escriba la cantidad transferida.
2. Deje «Nacedora» sin elegir y presione Guardar.
3. Elija una nacedora y presione Guardar.
4. Cree una transferencia nueva con la cantidad transferida en cero (o vacía) y sin nacedora; presione Guardar.

Resultado esperado:
- Paso 2: el sistema **no guarda** y muestra «Seleccione la nacedora de la planta para registrar la transferencia a nacedora». El campo aparece marcado como obligatorio («Nacedora *»).
- Paso 3: guarda.
- Paso 4: el primer aviso es por la cantidad: «Indique la cantidad de huevos transferidos (mayor que cero)» (la máquina nacedora se exige cuando la cantidad ya está informada).
- Una incubadora no vale como nacedora: el campo «Nacedora» solo ofrece nacedoras.
- La regla aplica **solo a registros nuevos**: las transferencias que ya existían sin máquina se siguen viendo y editando.
- El **tope** de la transferencia (que no se transfiera más de lo disponible) sigue esperando decisión: no lo califique (ver la tabla siguiente).

Evidencia a devolver: captura del mensaje del paso 2, captura del campo marcado como obligatorio y confirmación de que la transferencia con nacedora se guardó.

### HAT-S2-07 — Despacho de pollitos: la granja destino es obligatoria

Pasos:
1. Entre a «Gestión Avícola → Incubadora» y abra «Despacho de Pollitos». Elija el lote y las cantidades.
2. Deje «Granja destino» sin elegir y presione Guardar.
3. Elija una granja y presione Guardar.
4. Revise que el campo «Granja destino» aparece marcado como obligatorio.

Resultado esperado:
- Paso 2: el sistema **no guarda** y muestra «Indique la granja destino del despacho de pollitos».
- Paso 3: guarda (la granja debe ser propia, de la empresa; la lista solo ofrece granjas propias). Si se eligiera una granja ajena o inexistente, el sistema no guarda y avisa de que la granja destino no existe.
- Paso 4: el campo aparece marcado como obligatorio («Granja destino *»).
- La regla aplica **solo a registros nuevos**: los despachos de pollitos antiguos sin granja destino se siguen viendo y editando; en un despacho que ya declara su granja, no se puede quitar.
- El destinatario **externo** (ventas a terceros) no está implementado: no lo califique (ver la tabla siguiente).

Evidencia a devolver: captura del mensaje del paso 2 y confirmación de que el despacho con granja destino se guardó.

## Qué NO se puede re-probar todavía (esperan decisión o datos del cliente)

Estos puntos **no se pueden re-probar hoy**: el sistema se comporta igual que cuando usted lo probó, porque esperan una decisión o datos del cliente. **No acepte ni rechace** estos puntos: no son defectos nuevos y su observación ya quedó registrada.

| # | Punto que NO se puede re-probar todavía | Hallazgo | Por qué espera |
|---|---|---|---|
| 1 | Tope de la transferencia a nacedora (que no se transfiera más de lo disponible) | HAT-S2-06 | Falta decisión del Propietario; no está aprobado ni implementado |
| 2 | Destinatario externo en el despacho de pollitos (ventas a terceros y su catálogo) | HAT-S2-07 | Falta que el cliente confirme si hay ventas a terceros |
| 3 | Corregir cantidades de huevos de eventos **ya aprobados**, la cadena despacho → recepción → carga y las copias de cantidad de los lotes de trazabilidad de huevos | HAT-S2-03 | Falta decisión del Propietario (solo está aprobada la corrección de una recolección **no aprobada**) |
| 4 | Cero «conocido» explícito: poder guardar una jornada declarada «sin producción» (marcándola como tal) | RP-S1-01 (Sesión 1) | Falta que el proceso productivo confirme si existen jornadas sin producción declarada |

El punto 4 es de la Sesión 1 (Reproductoras–Producción); aparece aquí solo para que sepa qué **no** debe calificar.

## Cómo reportar

Igual que en la Sesión 1: para cada punto indique **pantalla**, **pasos**, **resultado obtenido** y **captura**.

Recuerde: **si algo no coincide con lo esperado, no lo corrija: anótelo** y envíelo con la captura.
