# Informe de cierre — GA-UAT-BREEDER-PRODUCTION-S1-HATCHERY-S2-INTEGRAL-20261221

## 1. Identidad del proyecto
Proyecto Global Avícola (repositorio GlobalAvicola, solo este proyecto). Rama develop. Base eb8976d (develop = main en árbol; main 81ef5c7 intacto). IMPLEMENTATION_SHA ba1493d1a3f4f408c0604a487bd20db6531b521f. El commit de certificación es el HEAD de develop que contiene este documento (SHA y verificación remota se informan al Propietario en el mensaje de cierre).

## 2. Documentos fuente
SESION 1 – REPRODUCTORA-PRODUCCIÓN 05-12-2026 (5 pp; RP-S1-01..05) y SESION 2 – INCUBADORA 16-12-2026 (7 pp; HAT-S2-01..07), de Yolinel Cortez.

## 3. Hallazgos
13 filas (12 escenarios; RP-S1-05 se divide en 05A y 05B): 2 corregidos técnicamente (RP-S1-05B, HAT-S2-05), 11 pendientes de decisión del Propietario. Clasificación: NEW_FINDING 6, PREVIOUS_DECISION_STILL_PENDING 7. Detalle en MASTER_FINDINGS.md/.csv (22 columnas por fila según el listado entregado en la delegación).

## 4. Dependencias entre sesiones
DEC-02 (cantidades de huevos), DEC-04 (máquina obligatoria), DEC-06 (destino de pollitos) y DEC-08 (ubicación del lote de incubadora) siguen PENDIENTES del Propietario desde la Sesión 1 de Incubadora (08-12); la Sesión 2 las reitera (HAT-S2-01..04, 06, 07). No se implementó ninguna.

## 5. Integridad de datos maestros
Las máquinas (incubators/hatchers) y los galpones (houses) no tienen company_id: se acotan por la empresa de su planta o granja (6c1ff5b). Antes, un usuario veía máquinas y galpones de otras empresas (hallazgo propio, no reportado por QA). La clasificación de recursos por empresa dejó de contradecirse. Observaciones no corregidas: la máquina sin planta declarada no se compara con la planta del evento; el backend no compara planta del evento con planta del lote; breeds sin company_id; límite limit=100 preexistente en las cargas de máquinas.

## 6. Reproductoras–Producción
RP-S1-05B corregido (peso promedio ≥ 0 y finito; backend 396c998, frontend 5ac2af3). RP-S1-01, 02, 03, 04, 05A pendientes (DEC-09, DEC-10, DEC-11, DEC-12). El selector «Incubadora destino» del despacho de huevos se dejó intacto a propósito.

## 7. Incubadora
HAT-S2-05 corregido (máquinas por planta y por empresa; 6c1ff5b y 1c60d5c). HAT-S2-01, 02, 03, 04, 06, 07 pendientes (DEC-08/13, DEC-02, DEC-04, DEC-06).

## 8. Decisiones de dominio
Nuevas: DEC-09 (recolección vacía), DEC-10 (destino/transporte del despacho de huevos), DEC-11 (planta destino de huevos), DEC-12 (contenido mínimo de la inspección de transporte), DEC-13 (conflicto planta/ubicación del lote). Cada una con recomendación, alternativas y riesgos en DOMAIN_DECISIONS.md. Ninguna ratificada.

## 9. Integridad de datos
Sin migración; cabeza Alembic i4d5e6f7a8b9. Sin cambios de datos. UNKNOWN ≠ 0 se conserva; no se insertan ceros artificiales (peso 0 se admite como valor declarado, vacío = desconocido). Fosa PRE-CARGA, eggs_in_process y semántica V3 de eggs_discarded sin tocar.

## 10. Pruebas
Backend completo 2219 passed, 60 skipped (posterior a mutaciones; 2218 + guardián corregido antes). Frontend 863 passed, 1 skipped; tsc y build limpios. E2E completo 228 passed (--workers=1). Mutaciones 14/14 matadas; restauración exacta desde ba1493d. Detalle en REGRESSION_MATRIX.md.

## 11. Git
Commits locales sobre develop: 6c1ff5b, 396c998, 5ac2af3, 1c60d5c, ba1493d y el commit de certificación. Sin ramas nuevas, sin `git add .`. Push solo a origin/develop por URL SSH explícita; la verificación (LOCAL_SHA = REMOTE_SHA, árbol) se informa en el mensaje de cierre.

## 12. UAT
UAT avicola.globaldv.net NO responde (TLS «unrecognized name»): UAT_DEPLOYMENT_PARITY = NOT_PROVEN y RUNTIME_EVIDENCE = NOT_PROVEN. Producción (avicola.liderpollo.online) sirve 81ef5c7, sin estos cambios y no se tocó. La Sesión 2 de Yolinel probablemente se ejecutó en producción en 81ef5c7 (YOLINEL_RUNTIME_SHA = NOT_PROVEN). Reinicio de claves qa.* autorizado el 14-12 sigue pendiente de que UAT responda.

## 13. Seguridad
Fuga entre empresas en maestros de máquinas y galpones cerrada y cubierta por pruebas y mutaciones. Sin secretos en el repositorio ni en los logs (escaneo con regex sobre todo lo commiteado). No se usó SuperAdmin para enmascarar errores. Sin llamadas a SAP.

## 14. Completitud de producto
Ver CERTIFICATION.md (menú, acción del usuario, validación, persistencia, historial, exportación, pendiente, OWNER_UAT_READY). Paquetes de re-prueba: RETEST_BREEDER_PRODUCTION_S1.md y RETEST_HATCHERY_S2.md.

## 15. Despliegue
PR_CREATED=NO · MAIN_CHANGED=NO · PRODUCTION_DEPLOYED=NO · AUTO_MERGE_MAIN=NO (no se ejecutó create-pr.sh).

## 16. Decisión final
BREEDER_PRODUCTION_S1 = PARTIAL · HATCHERY_S2 = PARTIAL · OWNER_UAT_READY = NO · OWNER_ACCEPTED = NO.
Siguiente paso: el Propietario decide DEC-02/04/06/08/09..13; el administrador restablece UAT con la SHA de develop; Yolinel re-prueba con los paquetes; luego SPEC de implementación por decisión ratificada.
