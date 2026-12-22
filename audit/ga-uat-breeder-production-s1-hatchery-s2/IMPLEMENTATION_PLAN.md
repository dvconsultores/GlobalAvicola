# Plan de implementación — UAT Reproductoras-Producción S1 / Incubadora S2

## Bloques ejecutados (rama develop, locales hasta el push)
| Bloque | Commit | Alcance |
|---|---|---|
| A — entidades canónicas y selectores | 6c1ff5b | Los maestros incubators, hatchers y houses se acotan por la empresa de su padre (planta o granja); ruta GET /masters/hatcheries/{id}/hatchers; la clasificación de recursos por empresa deja de contradecirse |
| C (backend) — peso promedio | 396c998 | avg_weight en aves y huevos: finito, ≥ 0; 0 admitido; None = desconocido; manejador 422 para entradas no finitas |
| C (frontend) — peso promedio | 5ac2af3 | validador pesoInvalido, input con min=0, claves i18n operations.weightNonNegative / weightNotANumber |
| E — máquinas de incubación | 1c60d5c | selector de máquina acotado a la planta elegida (carga, transferencia, filas genéricas); limpieza al cambiar de planta; etiqueta con la planta cuando no hay selección |

## Bloques no ejecutados y motivo
- B (recolección y despacho de huevos): DEC-09, DEC-10, DEC-11 pendientes del Propietario.
- C (inspección de transporte): DEC-12 pendiente.
- D (relación lote/planta): DEC-08 y DEC-13 pendientes.
- F (gobernanza de correcciones de cantidades): DEC-02 pendiente; prohibido implementarlo antes de ratificar la política.
- Pendientes de DEC-04 y DEC-06: validaciones de máquina obligatoria y destino de pollitos.
- G (E2E y certificación): ver CERTIFICATION.md.

## Sin migración
Ningún bloque ejecutado cambia el esquema: los filtros usan relaciones existentes (hatchery_id, farm_id, company_id del padre) y las restricciones de peso son de validación.

## Observaciones técnicas (no corregidas, sin decisión de dominio)
- La máquina sin hatchery_id declarado no se compara con la planta en validate_equipos_de_incubacion.
- El backend no compara la planta del evento con la planta del lote.
- breeds no tiene company_id (acotado por dos saltos anulables) y no se tocó.
- Las cargas de /masters/incubators y /masters/hatchers usan limit=100 (preexistente).
- El input de pesaje de weight_recording no tiene min=0 en la UI (el backend y las reglas del formulario ya exigen > 0).
- No hay verificación cruzada de tipo de máquina vs evento; los espacios de id son de tablas distintas (incubators/hatchers), se documenta como observación inofensiva.

## Orden propuesto tras las decisiones
1. DEC-04 y DEC-12 (sin migración). 2. DEC-09 y DEC-10. 3. DEC-11 y DEC-08/13 (con migración y SPEC propia). 4. DEC-02 (Bloque F, SPEC propia con mutaciones).

## Criterios de aceptación de lo ejecutado
- AC-A: un usuario de una empresa no ve incubadoras, nacedoras ni galpones de otra (tests test_uat_breeder_hatchery_s2_masters_tenancy.py y _houses_tenancy.py).
- AC-C: peso promedio negativo, NaN o infinito se rechaza con 422 (test_uat_breeder_hatchery_s2_weights.py y _validation_handler.py; uatBP.weightNonNegative.test.tsx).
- AC-E: con una planta elegida solo se listan sus máquinas y la máquina de otra planta se limpia al cambiar (uatBP.hatcheryMachines.test.tsx).
