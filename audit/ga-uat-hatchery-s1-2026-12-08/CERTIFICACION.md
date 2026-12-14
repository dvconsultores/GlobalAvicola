# GA-UAT-HATCHERY-S1-2026-12-08 — Certificación local

**Resultado: `HATCHERY_S1 = PARTIAL`.** Certificación local completa; sin certificación en UAT (`avicola.globaldv.net` no responde) y con 8 decisiones de dominio pendientes.

## Versiones

| | SHA |
|---|---|
| Línea base (`develop`) | `28fdf1f` |
| Implementación | `0feeaf3` |
| Prueba de destino (mutante M09) | `6ad50d3`, `4b45dd0` |
| **SHA de implementación final** | `4b45dd056c168d1ce127cd44a57c2c1480105b81` |
| `origin/main` (sin cambios) | `f0459ea` |

Sin migraciones. Sin cambios en `main`, producción, PR ni `.github/workflows`.

## Pruebas sobre `4b45dd0` (después de las mutaciones)

| Suite | Resultado | Log |
|---|---|---|
| Backend completo | 2183 passed · 60 skipped (igual que ejecuciones anteriores) · 0 failed | `N-postmutacion-backend.log` |
| Frontend | 136 archivos · 840 passed · 1 skipped | `N-postmutacion-frontend.log` |
| `tsc -b` / `vite build` | correctos | `N-postmutacion-frontend.log` |
| E2E completa (`--workers=1`) | 247 passed · 0 failed | `N-postmutacion-e2e.log` |
| Mutaciones | 12 de 12 muertas; árbol limpio tras restaurar por SHA | `M-mutaciones.log` |

- **La omisión del frontend** es condicional y anterior: `spec016.buildProvenance` solo ejecuta ese caso cuando el último commit no toca `backend/` ni `frontend/`. Se vuelve a comprobar tras el commit de certificación.
- **M09** (destino obligatorio del despacho de pollitos, `OD-10.b`) sobrevivió en la primera corrida: ninguna prueba exigía la regla. La primera versión de la prueba añadida fallaba por campos ausentes (no era válida como evidencia); se corrigió y se repitieron las 12 mutaciones.
- **RED por bloque:** `A1`…`H`, `A2b`. En el bloque A1 el rojo fue un error de importación; su comportamiento queda probado por los mutantes M06 y M07. El bloque A2 no tiene log rojo propio.

## Defectos hallados por la E2E durante la misión

1. La incubadora elegida no se veía cuando el lote tenía galpón. Corregido (A2) con prueba roja.
2. SPEC 008 afirmaba la cabecera antigua «Granja» en Historial; se actualizó al texto nuevo, con la misma exactitud.

## Integridad de datos

- Invariantes de inventario: corregir una cantidad de aves no deja saldo negativo ni rompe `BR-21`; la carga no supera lo disponible (`BR-03`).
- `UNKNOWN` sigue sin convertirse en 0: pruebas de `BR-03 UNKNOWN` y `O-15` en verde, y el mutante M10 muere.
- Doble conteo: el formulario envía clave de idempotencia.
- Datos históricos: no se escriben ni migran; los eventos antiguos sin granja se resuelven al leer.

## Seguridad

- **Empresas:** la máquina de otra empresa se rechaza (mutante M02). El filtro de etapa reutiliza el predicado de unidades existente.
- **Roles:** sin permisos nuevos. La revisión exige `review:read`.
- **Correcciones:** se conservan el valor original y `correction_logs`.
- **Adjuntos:** contenido acorde al tipo declarado, estado validado antes de escribir, nombre acotado, sin archivos huérfanos; 503 en español si falla el almacenamiento.

## Completitud de producto

| | |
|---|---|
| Dónde está | Lotes · Gestión Avícola · Historial (Operaciones) · Revisión · Aprobaciones · Reportes |
| Qué puede hacer el usuario | Ciclo completo de incubadora con adjuntos, revisión, corrección de aves, exportación y filtros |
| Qué se valida | Mínimos por operación, máquina activa y de la planta, sin negativos, `BR-03`, `BR-21` |
| Qué se guarda | Granja del lote, planta y máquina declaradas, cantidades, día de ovoscopia |
| Qué se revisa | Planta, máquina, cantidades y clases de huevo. **No** los adjuntos (X-05) |
| Qué se exporta | Reporte de lote (PDF y Excel) con «Granja / Incubadora» |
| Qué queda bloqueado | Recepción y despacho en lotes sin granja ni galpón (X-04, DEC-08); corrección de cantidades de huevos (DEC-02) |

## Ambientes (14-12-2026 15:43 -0500)

| | Resultado |
|---|---|
| UAT `avicola.globaldv.net` | No responde (TLS «unrecognized name»). `DEPLOYMENT_PARITY = NOT_PROVEN` |
| PROD `avicola.liderpollo.online` | `f0459ea` en backend y frontend (no incluye esta misión) |
| Ambiente donde probó Yolinel | `YOLINEL_TEST_ENVIRONMENT = NOT_PROVEN` |

**Para el administrador:** 1) restablecer el proxy y el certificado de `avicola.globaldv.net`; 2) si el volumen de adjuntos ya existe, ejecutar una vez `chown -R avicola:avicola /app/media` como `root` dentro del contenedor del backend: la imagen nueva solo fija el propietario en volúmenes vacíos.

## Decisión final

```text
HATCHERY_S1 = PARTIAL
CONFIRMED_DEFECTS_FIXED = YES (08 sin verificar en contenedor)
DOMAIN_DECISIONS_PENDING = 8
HATCHERY_V4_PRELOAD = CERTIFIED
BR03_UNKNOWN_SAFETY = CERTIFIED
O15_UNKNOWN_AGGREGATION = CERTIFIED
DEPLOYMENT_PARITY = NOT_PROVEN
DEVELOP_READY_FOR_PR = YES
OWNER_UAT_READY = NO
OWNER_ACCEPTED = NO
```

Faltan para `CERTIFIED`: UAT con paridad verificada y capturas, las decisiones `DEC-01..08` y la aceptación de la propietaria.

Documentos: `SEGUIMIENTO_HALLAZGOS.md`, `DECISIONES_PENDIENTES.md`, `PAQUETE_RETEST.md`, `screenshots/`.
