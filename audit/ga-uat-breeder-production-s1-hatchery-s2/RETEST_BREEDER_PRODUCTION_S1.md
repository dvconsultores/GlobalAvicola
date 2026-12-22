# Re-prueba — Reproductoras-Producción, Sesión 1 (05-12-2026)

## Antes de empezar
- La re-prueba solo es posible cuando el ambiente UAT (avicola.globaldv.net) esté restablecido con la versión corregida; el equipo técnico avisará. No use producción para esta prueba.
- Las claves de prueba las entrega el administrador por un canal seguro; no se escriben en este documento.
- Si algo no coincide con lo esperado, no lo corrija: anótelo y envíelo junto con su captura.

## Qué se corrigió y puede re-probar

### RP-S1-05B — Peso promedio negativo en Salida de aves

Pasos:
1. Entre a Gestión Avícola → Salida de aves y elija un lote de Reproductora-Producción.
2. En «peso promedio» de machos escriba -1 (y en hembras también -1).
3. Presione Guardar.
4. Repita con un valor válido (por ejemplo 2,5) y luego con el valor 0.

Resultado esperado:
- Con -1 el sistema NO guarda y muestra el mensaje «El peso promedio no puede ser negativo.» (o el campo no acepta el valor).
- Con un valor válido y con 0, el sistema debe guardar si el resto de la información es válida.

Evidencia a devolver: captura de la pantalla con el mensaje y confirmación de que el valor válido se guardó.
Aplica a machos y hembras, y también al peso promedio de huevos.

## Qué NO se puede re-probar todavía (esperan decisión del Propietario)

| Hallazgo | Tema | Decisión |
|---|---|---|
| RP-S1-01 | Recolección de huevos vacía | DEC-09 |
| RP-S1-02 | Despacho de huevos: destino y transporte según el tipo de destino | DEC-10 |
| RP-S1-03 | «Incubadora destino» debe listar plantas, no máquinas | DEC-11 (requiere cambio de esquema) |
| RP-S1-04 | Inspección de transporte vacía en despacho de huevos | DEC-12 |
| RP-S1-05A | Inspección de transporte vacía en salida de aves | DEC-12 |

Nota: para estos puntos el sistema se comporta igual que cuando usted lo probó. No son defectos nuevos: su observación quedó registrada como evidencia y espera la decisión del Propietario sobre la regla de negocio.

## Cómo reportar
Para cada punto indique: pantalla, pasos, resultado obtenido y captura.
