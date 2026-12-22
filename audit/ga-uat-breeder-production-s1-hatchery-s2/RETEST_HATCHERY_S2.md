# Re-prueba — Incubadora, Sesión 2 (16-12-2026)

## Antes de empezar
- Mismas condiciones que en la Sesión 1: la re-prueba solo es posible cuando el ambiente UAT (avicola.globaldv.net) esté restablecido con la versión corregida; el equipo técnico avisará. No use producción para esta prueba.
- Las claves de prueba las entrega el administrador por un canal seguro; no se escriben en este documento.
- Si algo no coincide con lo esperado, no lo corrija: anótelo y envíelo junto con su captura.

## Qué se corrigió y puede re-probar

### HAT-S2-05 — Máquinas de la planta elegida

Pasos:
1. Entre a Gestión Avícola → Incubadora → Carga de incubación.
2. Elija la Incubadora (Planta) A.
3. Abra la lista «Incubadora (máquina)»: deben aparecer solo las máquinas de la planta A.
4. Elija una máquina y luego cambie a la planta B: la máquina elegida debe quedar vacía y la lista debe mostrar solo las máquinas de la planta B.
5. Repita lo mismo en Transferencia a Nacedora, con la lista de nacedoras.
6. Sin elegir planta, la lista muestra las máquinas con el nombre de su planta al lado.

Adicional (lo revisa el equipo técnico): un usuario de una empresa no ve máquinas ni galpones de otra empresa. Usted no necesita probar este punto.

## Qué NO se puede re-probar todavía (esperan decisión del Propietario)

| Hallazgo | Tema | Decisión |
|---|---|---|
| HAT-S2-01 | El lote de incubadora pide granja/galpón en lugar de la planta | DEC-08 / DEC-13 |
| HAT-S2-02 | Dos registros de una misma planta (planta y granja del lote) | DEC-08 / DEC-13 |
| HAT-S2-03 | Corrección de cantidades de huevos | DEC-02 |
| HAT-S2-04 | Máquina obligatoria en la carga de incubación | DEC-04 |
| HAT-S2-06 | Máquina nacedora obligatoria en la transferencia | DEC-04 |
| HAT-S2-07 | Destino obligatorio en el despacho de pollitos | DEC-06 |

Nota: hoy el sistema permite guardar sin esas selecciones, igual que cuando usted lo probó; es una regla de negocio pendiente, no un defecto nuevo.

## Cómo reportar
Igual que en la Sesión 1: para cada punto indique pantalla, pasos, resultado obtenido y captura.
