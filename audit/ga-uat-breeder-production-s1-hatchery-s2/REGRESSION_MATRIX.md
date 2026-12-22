# Matriz de regresión — UAT Reproductoras-Producción S1 / Incubadora S2

IMPLEMENTATION_SHA: ba1493d1a3f4f408c0604a487bd20db6531b521f (rama develop; base eb8976d).

## Ejecuciones completas

| Suite | Momento | Resultado | Log |
|---|---|---|---|
| Backend completo | previo a mutaciones | 2218 passed, 60 skipped, 1 failed (guardián de rutas 243→244 por la ruta nueva GET /masters/hatcheries/{id}/hatchers; avance consciente) | F1-regresion-backend-completa.log |
| Guardián de rutas corregido | tras el avance | 21 passed | F2-guardian-rutas.log |
| Backend completo | posterior a mutaciones | 2219 passed, 60 skipped, 0 failed (35 min 06 s) | N1-postmutacion-backend-completa.log |
| Frontend completo | previo | 138 archivos, 863 passed, 1 skipped | F3-frontend-completo.log |
| Frontend completo | posterior a mutaciones | 138 archivos, 863 passed, 1 skipped | N2-postmutacion-frontend-completo.log |
| tsc -b | previo y posterior | sin errores | F4-tsc.log, N3-postmutacion-tsc.log |
| vite build | previo | construido sin errores (avisos preexistentes de tamaño de chunk) | F5-vite-build.log |
| E2E dirigido (p20) | tras implementar | 2 passed | G1-e2e-dirigido.log |
| E2E completo (--workers=1, proyecto procesos) | tras implementar | 228 passed (16,8 min) | G2-e2e-completo.log |

Los skips (60 backend, 1 frontend) son los mismos antes y después; no se agregaron skips ni se relajaron pruebas. Cabeza Alembic sin cambios: i4d5e6f7a8b9; sin migraciones.

## Regresión de elementos históricos críticos

| Elemento | Pruebas que lo cubren | Resultado |
|---|---|---|
| HATCHERY_V4_PRELOAD (fosa PRE-CARGA; eggs_in_process = cargados − transferidos) | backend test_cutover_hatchery_v4_od02.py y test_cutover_hatchery_v4.py; E2E proceso-spec018d | PASS (suites completas) |
| BR03_UNKNOWN_SAFETY (UNKNOWN ≠ 0, falla segura) | backend test_cutover_hatchery_v4_br03_unknown.py; E2E proceso-spec018e | PASS |
| O15_UNKNOWN_AGGREGATION | backend test_cutover_hatchery_v4_o15.py; E2E proceso-spec018c | PASS |
| BREEDER_CRIA_SESSION2 | backend test_uat_s2_* (correcciones, decisiones del Propietario, pins de operaciones, filtros de revisión, contrato de escritura); E2E proceso-spec020, 020b | PASS |
| O23_NULL_TO_MASTER | backend test_uat_s2_o23_null_to_master.py; E2E proceso-spec020c | PASS |
| USER_BU_PANEL | frontend gaFe02.userBuPanel.test.tsx y uatAdminRbac.userBuPanel.test.tsx | PASS |
| Semántica V3 de eggs_discarded | backend test_cutover_hatchery_v4*.py; no se tocó código de cutover | PASS, sin cambios |
| UAT Incubadora S1 (SPEC 021) | E2E proceso-spec021-uat-hatchery-s1 y pruebas backend/frontend asociadas | PASS |

Los cuatro bloques ejecutados solo modifican maestros (masters/service.py, masters/router.py), esquemas de operaciones (operations/schemas.py), main.py (manejador 422) y el formulario de operaciones; no tocan cutover, cálculo de saldos ni descartes.

## Mutaciones (sensibilidad)

14 mutaciones, 14 matadas (KILLED), restauración exacta con `git restore --source=ba1493d1a3f4f408c0604a487bd20db6531b521f -- <archivo>`; detalle en M1-mutaciones-backend.log (M01–M08) y M3-mutaciones-frontend.log (M09–M14); pasadas posteriores en M2-postmutacion-backend.log y M4-postmutacion-frontend.log.

Mapa: M01–M03 peso negativo o no finito aceptado; M04 manejador 422 desregistrado; M05–M07 máquinas y galpones de otra empresa visibles; M08 ruta de nacedoras sin control de empresa; M09–M12 filtro y limpieza de máquinas por planta; M13–M14 validador de peso del formulario.

Observación: el E2E completo reescribe evidencia histórica trackeada de otras certificaciones bajo audit/; se restauró con git restore antes de commitear.
