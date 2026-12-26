# Re-prueba — Reproductoras–Producción, Sesión 1 (prueba hecha el 05-12-2026)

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

### RP-S1-05B — Peso promedio negativo en «Salida de Aves» (ya corregido en la sesión anterior)

Pasos:
1. Entre a «Gestión Avícola → Reproductoras → Producción» y abra «Salida de Aves» para un lote de Reproductora–Producción.
2. En «peso promedio» de machos escriba -1 (y en hembras también -1).
3. Presione Guardar.
4. Repita el registro con un valor válido (por ejemplo 2,5) y luego con el valor 0.
5. Repita una vez con el campo «peso promedio» **vacío**.

Resultado esperado:
- Con -1 el sistema **no guarda** y muestra «El peso promedio no puede ser negativo.».
- Con un valor válido y con 0, el sistema **guarda** si el resto de la información es válida.
- Con el campo vacío, el sistema **guarda**: vacío significa «peso desconocido» (no se rellena con cero).
- Si consigue escribir un texto no numérico en ese campo, el sistema **no guarda** y muestra «El peso promedio debe ser un número.».

Evidencia a devolver: captura con el mensaje del valor negativo y confirmación (captura) de que el valor válido y el 0 se guardaron.

Aplica a machos y hembras, y también al peso promedio de huevos.

### RP-S1-01 — Recolección de huevos sin ninguna cantidad

Pasos:
1. Entre a «Gestión Avícola → Reproductoras → Producción» y abra «Recolección de Huevos».
2. Elija un lote de Reproductora–Producción y **deje todas las cantidades de huevos sin escribir** (ningún número en ningún tipo de huevo).
3. Presione Guardar.
4. Cree otra recolección y escriba **0** de forma explícita en un tipo de huevo (aunque sea en uno solo); guarde.
5. Cree una tercera recolección con una cantidad real (por ejemplo 120 fértiles); guarde.

Resultado esperado:
- Paso 3: el sistema **no guarda** y muestra «Registre la cantidad de al menos un tipo de huevo en la recolección».
- Paso 4: el sistema **sí guarda**: un cero escrito de forma explícita se sigue aceptando. (La regla es «ninguna cantidad informada», no «al menos una cantidad mayor que cero».) Si el paso 4 se rechaza, anótelo como hallazgo.
- Paso 5: guarda normalmente.

Evidencia a devolver: captura del mensaje del paso 3 y captura de que la recolección con 0 y la recolección con cantidad se guardaron.

### RP-S1-02 — Despacho de huevos: el destino se declara y el transporte depende del destino

Pasos:
1. Entre a «Gestión Avícola → Reproductoras → Producción» y abra «Despacho de Huevos». Elija lote y cantidades.
2. Con «Tipo de destino» en «Planta incubadora», **no** elija planta ni transporte; presione Guardar.
3. Elija ahora una planta en «Planta incubadora destino» y deje «Transporte» vacío; presione Guardar.
4. Elija un «Transporte» y guarde.
5. Cree otro despacho, cambie «Tipo de destino» a «Otro destino (granja)», elija la granja y deje «Transporte» vacío; guarde.

Resultado esperado:
- Paso 2: el sistema **no guarda** y muestra «Indique el destino del despacho de huevos».
- Paso 3: el sistema **no guarda** y muestra «El transporte es obligatorio cuando los huevos se despachan a una planta incubadora».
- Paso 4: guarda.
- Paso 5: guarda sin transporte (el transporte solo es obligatorio cuando el destino es una planta incubadora).

Evidencia a devolver: captura de los dos mensajes (pasos 2 y 3) y confirmación de que el despacho con transporte y el despacho con «Otro destino (granja)» se guardaron.

### RP-S1-03 — «Planta incubadora destino»: la lista muestra plantas, no máquinas

Pasos:
1. Entre a «Gestión Avícola → Reproductoras → Producción» y abra «Despacho de Huevos».
2. Deje «Tipo de destino» en «Planta incubadora».
3. Abra la lista «Planta incubadora destino» y revise qué aparece.
4. Elija una planta, elija un «Transporte» y guarde.
5. Abra el detalle del despacho que acaba de guardar y revise la fila «Planta incubadora destino».

Resultado esperado:
- La lista «Planta incubadora destino» ofrece **plantas incubadoras**, no máquinas incubadoras.
- El despacho se guarda con la planta elegida y el detalle muestra esa planta.
- Si vuelve a ver máquinas incubadoras en esa lista, anótelo como hallazgo.
- Los despachos antiguos que habían guardado una máquina se siguen leyendo: muestran su planta deducida y no se reescriben (no es un defecto).

Evidencia a devolver: captura de la lista abierta y captura del detalle del despacho con la planta destino.

### RP-S1-04 — Inspección de transporte en el «Despacho de Huevos»

Pasos:
1. Entre a «Gestión Avícola → Reproductoras → Producción» y abra «Despacho de Huevos». Prepare un despacho válido (lote, cantidades, destino y transporte).
2. Abra el bloque «Inspeccion del transporte» y escriba **un solo dato válido** (por ejemplo «Temperatura» = 22); guarde.
3. Cree otro despacho igual, pero escriba un valor fuera de rango (por ejemplo «Temperatura» = 999); guarde.
4. Cree otro despacho más dejando el bloque «Inspeccion del transporte» **completamente vacío**; guarde.

Resultado esperado:
- Paso 2: guarda. Una inspección es válida con **al menos un** parámetro con valor dentro de su rango: estado de jaulas, densidad, temperatura entre 0 y 50 °C, ventilación, higiene del vehículo o duración del viaje.
- Paso 3: el sistema **no guarda** y muestra «Registre al menos un parámetro de la inspección de transporte con un valor válido (estado de jaulas, densidad, temperatura entre 0 y 50 °C, ventilación, higiene o duración)»; además, junto al campo, aparece «Valor fuera del rango admitido».
- Paso 4: guarda. Un bloque de inspección vacío se entiende como «no se registró inspección» y hoy **ningún campo de la inspección es obligatorio**. (Aviso: el campo «Transporte» sí es obligatorio cuando el destino es una planta incubadora; es otra cosa.)
- Las observaciones o la evidencia de la inspección **no** sustituyen a los parámetros.

Evidencia a devolver: captura del mensaje del paso 3 y confirmación de los pasos 2 y 4.

### RP-S1-05A — Inspección de transporte en «Salida de Aves» (mismo criterio que RP-S1-04)

Pasos:
1. Entre a «Gestión Avícola → Reproductoras → Producción» y abra «Salida de Aves» para un lote de Reproductora–Producción.
2. Elija un «Transporte», abra el bloque «Inspeccion del transporte», escriba **un solo dato válido** (por ejemplo «Estado de jaulas» = «Bueno»); guarde.
3. Cree otra salida igual y escriba un valor fuera de rango (por ejemplo «Densidad (aves/m²)» = 5000); guarde.
4. Cree otra salida igual dejando el bloque de la inspección **completamente vacío**; guarde.

Resultado esperado:
- Paso 2: guarda (una inspección es válida con al menos un parámetro dentro de rango).
- Paso 3: el sistema **no guarda** y muestra «Registre al menos un parámetro de la inspección de transporte con un valor válido (estado de jaulas, densidad, temperatura entre 0 y 50 °C, ventilación, higiene o duración)»; junto al campo, «Valor fuera del rango admitido».
- Paso 4: guarda (el transporte sigue siendo opcional en la salida de aves, igual que antes).
- El criterio es el mismo que en el despacho de huevos: es una sola regla para las dos pantallas.

Evidencia a devolver: captura del mensaje del paso 3 y confirmación de los pasos 2 y 4.

## Qué NO se puede re-probar todavía (esperan decisión o datos del cliente)

Estos puntos **no se pueden re-probar hoy**: el sistema se comporta igual que cuando usted lo probó, porque esperan una decisión o datos del cliente. **No acepte ni rechace** estos puntos: no son defectos nuevos y su observación ya quedó registrada.

| # | Punto que NO se puede re-probar todavía | Hallazgo | Por qué espera |
|---|---|---|---|
| 1 | Cero «conocido» explícito: poder guardar una jornada declarada «sin producción» (marcándola como tal) | RP-S1-01 (Sesión 1) | Falta que el proceso productivo confirme si existen jornadas sin producción declarada |
| 2 | Tope de la transferencia a nacedora (que no se transfiera más de lo disponible) | HAT-S2-06 (Sesión 2) | Falta decisión del Propietario; no está aprobado ni implementado |
| 3 | Destinatario externo en el despacho de pollitos (ventas a terceros y su catálogo) | HAT-S2-07 (Sesión 2) | Falta que el cliente confirme si hay ventas a terceros |
| 4 | Corregir cantidades de huevos de eventos **ya aprobados**, la cadena despacho → recepción → carga y las copias de cantidad de los lotes de trazabilidad de huevos | HAT-S2-03 (Sesión 2) | Falta decisión del Propietario (solo está aprobada la corrección de una recolección **no aprobada**) |

Los puntos 2, 3 y 4 son de la Sesión 2 (Incubadora); aparecen aquí solo para que sepa qué **no** debe calificar.

Contraste con lo que **sí** cambió: hoy el cero explícito en la recolección se sigue aceptando (RP-S1-01) y **no** se exige que la recolección traiga «al menos una cantidad mayor que cero»; eso sigue esperando decisión.

## Cómo reportar

Para cada punto indique: **pantalla**, **pasos**, **resultado obtenido** y **captura**.

Recuerde: **si algo no coincide con lo esperado, no lo corrija: anótelo** y envíelo con la captura.
