# Certificación local — UAT Reproductoras-Producción S1 / Incubadora S2 (21-12-2026)

## Alcance certificado (LOCAL)

- RP-S1-05B (peso promedio negativo): CERTIFICADO_LOCAL. Backend (396c998) y frontend (5ac2af3); pruebas test_uat_breeder_hatchery_s2_weights.py (11), _validation_handler.py (3), uatBP.weightNonNegative.test.tsx (9); E2E RP-E2E-05B; mutaciones M01–M04, M13–M14 matadas.
- HAT-S2-05 (máquinas por planta y aislamiento entre empresas): CERTIFICADO_LOCAL. Backend (6c1ff5b) y frontend (1c60d5c); pruebas masters_tenancy (7), houses_tenancy (3), uatBP.hatcheryMachines.test.tsx (10); E2E HAT-E2E-05; mutaciones M05–M12 matadas.

## Alcance NO certificado

Los 11 hallazgos restantes siguen PENDING_OWNER_DECISION (ver DOMAIN_DECISIONS.md): RP-S1-01..05A, HAT-S2-01..04, 06, 07. No se implementó ninguna regla de dominio sin ratificación; el Bloque F (corrección de cantidades) no se tocó.

## Decisión

- BREEDER_PRODUCTION_S1 = PARTIAL (1 de 6 hallazgos corregido; 5 esperan decisión).
- HATCHERY_S2 = PARTIAL (1 de 7 corregido; 6 esperan decisión).
- UAT_DEPLOYMENT_PARITY = NOT_PROVEN: avicola.globaldv.net no responde (TLS «unrecognized name»); producción (avicola.liderpollo.online) sirve 81ef5c7, que NO contiene estos cambios. RUNTIME_EVIDENCE = NOT_PROVEN.
- OWNER_UAT_READY = NO (requiere restablecer UAT con la SHA de develop y retest de Yolinel con los paquetes RETEST_*.md).
- OWNER_ACCEPTED = NO.

## Completitud de producto (por corrección)

| Campo | RP-S1-05B | HAT-S2-05 |
|---|---|---|
| Dónde está en el menú | Gestión Avícola → Salida de aves y Recolección de huevos | Gestión Avícola → Incubadora → Carga de incubación y Transferencia a nacedora |
| Qué puede hacer el usuario | Registrar peso promedio ≥ 0 (0 válido; vacío = desconocido) | Elegir la máquina entre las de la planta elegida |
| Qué se valida | Finito y ≥ 0 en servidor (422) y en el formulario (mensaje) | Máquinas acotadas por empresa y por planta; máquina incompatible se limpia al cambiar de planta |
| Qué se persiste | avg_weight tal como se ingresó; sin ceros artificiales | hatchery_params con la máquina de la planta elegida |
| Aparece en historial/revisión | Sí, sin cambios | Sí, sin cambios |
| Exportación | Sin cambios | Sin cambios |
| Pendiente | Inspección de transporte (DEC-12) | Máquina obligatoria (DEC-04), ubicación del lote (DEC-08/13) |
| OWNER_UAT_READY | NO (UAT caído) | NO (UAT caído) |

## Seguridad y datos

Sin migración, sin cambios de datos, sin secretos en el repositorio ni en los logs (escaneo con regex sobre todo lo commiteado). La fuga entre empresas en /masters/incubators|hatchers|houses queda cerrada. Sin despliegue a producción, sin PR, sin cambios en main.
