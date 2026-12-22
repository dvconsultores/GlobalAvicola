# Certificación — GA-BREEDER-HATCHERY-OWNER-DECISIONS-AND-UAT-RECOVERY-04

**Fecha:** 22-12-2026 · **Rama:** `develop` · **Base:** `9885c211f30b94ad9b2851202fcdb711d2b0ae07` · **Commit de pruebas (IMPLEMENTATION_SHA):** `fc65d1fd74ad2a0810a33478c148541b7ddd52de`

## Qué se certifica

1. **Aislamiento entre empresas de máquinas y galpones (local):** PASS. 30 pruebas nuevas, 8/8 mutaciones detectadas, regresión posterior dirigida de 94 pruebas verdes con el árbol de producto idéntico a `fc65d1f`. Detalle: `CERTIFICACION_AISLAMIENTO_MAESTROS.md`.
2. **Paridad del artefacto publicado:** PASS. Las imágenes `:dev` de backend y frontend declaran la revisión `ab35aeb4ed2cf4e82d251a5d66b6c1f848a6c0ae`, igual que `origin/develop` (verificado el 22-12-2026 13:07 UTC; el flujo de publicación reconstruye `:dev` en cada push a `develop`, y el código de producto es idéntico al de `9885c211`).
3. **Diagnóstico de UAT:** causa raíz demostrada (Nginx Proxy Manager sin Proxy Host ni certificado para `avicola.globaldv.net`). Detalle: `UAT_DIAGNOSTICO_Y_RECUPERACION.md`.
4. **Paquete de decisiones para ratificación:** nueve decisiones con regla recomendada, alternativa, riesgo, impacto en datos y esquema, compatibilidad histórica y hecho a confirmar con el cliente. Detalle: `RATIFICACION_PROPIETARIA.md`, `MATRIZ_APROBACION.csv`, `ANALISIS_ESTRUCTURAL.md`.

## Qué NO se certifica

- **Paridad del ambiente UAT** (`UAT_BACKEND_SHA`, `UAT_FRONTEND_SHA`): **NOT_PROVEN**. El ambiente no responde.
- **Verificación de contenido en UAT** de las correcciones `RP-S1-05B` y `HAT-S2-05`: **no realizada** (bloqueada).
- **Ninguna de las nueve decisiones de dominio**: ninguna está ratificada ni implementada. `UNAUTHORIZED_DOMAIN_CHANGES = 0`.
- La regresión completa de backend, frontend y E2E **no se repitió**: esta tarea no modificó ningún archivo de producto (solo pruebas y documentación). Los resultados vigentes son los de `9885c21`: backend 2219 passed, frontend 863 passed, E2E 228 passed, mutaciones 14/14.

## Restricciones respetadas

Sin PR, sin cambios en `main`, sin despliegue a producción, sin cambios de esquema, sin acceso al servidor de UAT, sin rotación de cuentas `qa.*`, sin proyectos ajenos. Evidencia histórica de otras certificaciones no sobrescrita (no se ejecutó el E2E completo).

## Evidencia

`T1-tenancy-cert.log`, `T2-mutaciones-tenancy.log`, `T3-postmutacion-tenancy.log`, `U1-sondeo-uat.txt`. Escaneo de secretos sobre toda la carpeta: 0 coincidencias.
