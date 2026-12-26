# YOLINEL RETEST READINESS — GA-CORRECT-URL-RUNTIME-CERTIFICATION-AND-OWNER-UAT-GATE-06

**Tarea:** `GA-CORRECT-URL-RUNTIME-CERTIFICATION-AND-OWNER-UAT-GATE-06` · **Fecha:** 25-12-2026 · **Proyecto:** Global Avícola ·
**URL de la revisión:** `https://avicola.soluciones-innova.net/login` (UAT, ejecuta develop `029fcee`) ·
**Revisora:** Yolinel (revisora funcional de la propietaria).

**No use producción para esta revisión.** `https://avicola.liderpollo.online` está en `main` `81ef5c7` y **no** tiene estas
correcciones: no se tocó y no sirve para esta re-prueba.

---

## 1. Compuertas del retest técnico

| Compuerta | Valor | Base |
|---|---|---|
| `PUBLIC_URL_ACCESSIBLE` | `YES` | `GET /login` = `200`, HTTP/2, sin redirecciones y sin `-k` (`RUNTIME_VERIFICATION.md` §3) |
| `TLS_VALID` | `YES` | Emisor Let's Encrypt, SAN comodín `*.soluciones-innova.net`, vigente 27-11-2026 → 25-02-2027, `ssl_verify_result=0` (`RUNTIME_VERIFICATION.md` §2) |
| `ENVIRONMENT_IDENTIFIED` | `YES (UAT)` | SHA público = `develop`, `environment "development"`, build posterior al push de `029fcee` (`ENVIRONMENT_IDENTITY.md` §3 y §6) |
| `RUNTIME_SHA_VERIFIED` | `YES (029fcee, DEPLOYMENT_PARITY=PASS)` | `bash scripts/verify_runtime_sha.sh https://avicola.soluciones-innova.net 029fceedd2cf85fd0a39d3673cc920c530c49d5c` → `PASS`, `rc=0`; contra-prueba con `81ef5c7` → `FAIL` (esperado) |
| `PUBLIC_CONTENT_VERIFIED` | `YES (huellas; ver FEATURE_FINGERPRINTS.md)` | Locales es/en idénticos byte a byte al repo; cadenas de RP-S1-05B, DEC-10/DEC-11, DEC-06 fase 1 y DEC-02 fase 1 presentes en el bundle servido |
| `TECHNICAL_RETEST_READY` | `YES (condicionado a la entrega de cuentas)` | Técnicamente listo: ambiente correcto, paridad PASS, contenido verificado. Sin cuentas no hay retest ejecutable |

---

## 2. Compuertas de `OWNER_UAT_READY`

| Compuerta | Valor | Motivo |
|---|---|---|
| `ENVIRONMENT` | `UAT (YES)` | El host público sirve `develop` `029fcee`, no `main` |
| `AUTHORIZED_TEST_ACCOUNTS` | `NO` | No hay cuentas de prueba **entregadas ni probadas**; no se restablecieron claves (sin acceso a la base de pruebas) |
| `REQUIRED_FEATURES_DEPLOYED` | `YES` | Las 13 correcciones y las decisiones ratificadas están en el código servido (paridad PASS; huellas en `FEATURE_FINGERPRINTS.md`) |
| `TEST_DATA_AVAILABLE` | `NOT_VERIFIED` | Requiere sesión. El conjunto `QA-DEMO-V1` se cargó en un **runtime anterior** (2026-10-19, `audit/qa-integral-dataset/09_RUNTIME_VERIFICATION.md`); **no se ha comprobado** en este runtime |
| `RETEST_PACKAGE_READY` | `YES (paquetes actualizados)` | `audit/ga-uat-breeder-production-s1-hatchery-s2/RETEST_BREEDER_PRODUCTION_S1.md` y `RETEST_HATCHERY_S2.md`, ya con la URL vigente y la versión `029fcee` |

```text
OWNER_UAT_READY = NO   (hasta que el administrador entregue y pruebe las cuentas y se verifiquen los datos de prueba)
FULL_FUNCTIONAL_RETEST_READY = NO   (hay 4 decisiones/datos pendientes)
```

---

## 3. Tabla de los 13 hallazgos

Hechos tomados de `audit/ga-owner-domain-decisions-sec04-uat-enablement-05/TASK_CLOSURE_REPORT.md` y de los dos paquetes de retest
ya actualizados (`RETEST_BREEDER_PRODUCTION_S1.md` / `RETEST_HATCHERY_S2.md`).

| Hallazgo | Pantalla / regla | Estado actual | Regla y commit de implementación |
|---|---|---|---|
| **RP-S1-01** | Recolección de huevos sin ninguna cantidad | `FIXED_RETESTABLE` | `RR-36` (rechaza la recolección sin ninguna cantidad informada; el **cero explícito sigue aceptado**) · `e2b15db` |
| **RP-S1-02** | Despacho de huevos: destino declarado y transporte según destino | `FIXED_RETESTABLE` | `RR-40` «Indique el destino del despacho de huevos» y `RR-41` «El transporte es obligatorio cuando los huevos se despachan a una planta incubadora» · `ad92aca` (migración `k6f7a8b9c0d1`) |
| **RP-S1-03** | «Planta incubadora destino» muestra plantas, no máquinas | `FIXED_RETESTABLE` | `RR-40` con columna propia `operational_events.destination_hatchery_id`; el histórico se **lee** deduciendo su planta, sin transformarse · `ad92aca` |
| **RP-S1-04** | Inspección de transporte en Despacho de Huevos | `FIXED_RETESTABLE` | `RR-35` (un validador único: válida con ≥1 parámetro en rango; vacío = «no se registró»; observaciones y evidencia no sustituyen) · `e2b15db` |
| **RP-S1-05A** | Inspección de transporte en Salida de Aves | `FIXED_RETESTABLE` | `RR-35`, mismo criterio y mismo componente; el transporte sigue opcional (`SPEC 015 D3`) · `e2b15db` |
| **RP-S1-05B** | Peso promedio negativo en Salida de Aves | `FIXED_RETESTABLE` (ya corregido en la sesión anterior) | Regla técnica de no negatividad (`0` se admite; vacío = desconocido, sin ceros artificiales; texto no numérico rechazado) · backend `396c998`, frontend `5ac2af3` |
| **HAT-S2-01** | La planta incubadora es la ubicación del lote de incubadora | `FIXED_RETESTABLE` | `RR-39` «La planta solo puede asignarse a un lote de incubadora» y `RR-38`; columna opcional `lots.hatchery_id` (migración `j5e6f7a8b9c0`), sin granjas ficticias · `1aa2236` |
| **HAT-S2-02** | Dos recepciones de la misma planta muestran el mismo origen | `FIXED_RETESTABLE` | `RR-38` «La planta del evento no coincide con la planta del lote»; la planta del evento se hereda del lote si no se indica; marca derivada de solo lectura `hatchery_review_required` (no reescribe nada) · `1aa2236` |
| **HAT-S2-03** | Corregir la cantidad de huevos de una recolección **no aprobada** | `FIXED_RETESTABLE` | `RR-43` «La corrección de la cantidad de huevos solo se admite en la recolección de huevos» y `BR-02` (saldo fértil imposible); solo `egg_movements[<id>].quantity`, con traza, permiso y revisión por otro usuario · `7158d26` |
| **HAT-S2-04** | Carga de incubación: la máquina incubadora es obligatoria | `FIXED_RETESTABLE` | `RR-37` «Seleccione la incubadora de la planta para registrar la carga de incubación»; solo registros nuevos, sin retroactividad · `d2c4a3c` |
| **HAT-S2-05** | Selector de máquina acotado a la planta elegida | `FIXED_RETESTABLE` (ya corregido en la sesión anterior) | Filtro por planta y limpieza al cambiar de planta; backend acota `incubators`/`hatchers`/`houses` por la empresa de su padre y añade `GET /masters/hatcheries/{id}/hatchers` · backend `6c1ff5b`, frontend `1c60d5c` |
| **HAT-S2-06** | Transferencia a nacedora: la máquina nacedora es obligatoria | `FIXED_RETESTABLE` | `RR-37` «Seleccione la nacedora de la planta para registrar la transferencia a nacedora»; incubadora y nacedora no intercambiables; solo registros nuevos · `d2c4a3c` |
| **HAT-S2-07** | Despacho de pollitos: la granja destino (propia) es obligatoria | `FIXED_RETESTABLE` | `RR-42` «Indique la granja destino del despacho de pollitos»; la granja ajena sigue siendo `BR-07` (`verificar_ubicacion`, `tenancy.py`); `PUT` no retroactivo · `eda0d01` |

```text
HALLAZGOS_TOTAL = 13
CORREGIDOS_Y_RETESTABLES = 13   (RP-S1-01, 02, 03, 04, 05A, 05B · HAT-S2-01..07)
PENDIENTES_DE_CORREGIR = 0      (de los 13 hallazgos originales)
```

> **Honradez.** `FIXED_RETESTABLE` significa «corregido en el código servido (ancestro verificado de `029fcee`), listo para
> re-probar». **No** significa «re-probado en el navegador»: no se ejercitó ninguna pantalla porque **no hay cuentas**.
---

## 4. Alcance EXCLUIDO de la aceptación (no calificar)

Estos puntos **no se pueden re-probar hoy**: el sistema se comporta igual que cuando Yolinel lo probó, porque esperan una
**decisión o un dato del cliente**. Los paquetes de retest piden expresamente **no aceptarlos ni rechazarlos**.

| # | Punto excluido | Hallazgo | Depende de | Decisión de dominio |
|---|---|---|---|---|
| 1 | Cero «conocido» explícito: guardar una jornada declarada «sin producción» (y la alternativa B, «al menos una cantidad > 0») | RP-S1-01 | Falta que el proceso productivo confirme si existen jornadas sin producción declarada | `DEC-09` (`KNOWN_ZERO` / alternativa B) |
| 2 | Tope de la transferencia a nacedora: no transferir más de lo disponible | HAT-S2-06 | Falta decisión del Propietario; no está aprobado ni implementado | `DEC-04` (tope de transferencia) |
| 3 | Destinatario **externo** en el despacho de pollitos (ventas a terceros y su catálogo) | HAT-S2-07 | Falta que el cliente confirme si hay ventas a terceros | `DEC-06` fase 2 |
| 4 | Corregir cantidades de huevos de eventos **ya aprobados**, la cadena despacho → recepción → carga y las copias de cantidad de los lotes de trazabilidad (`EggBatch`) | HAT-S2-03 | Falta decisión del Propietario (solo está aprobada la corrección de una recolección **no aprobada**) | `DEC-02` fase 2 |

```text
DOMAIN_DECISIONS_PENDING = 4
VERIFICACIONES_PENDIENTES_DEL_ADMINISTRADOR = 1   (consulta de solo lectura a la base real de DEC-14 §7 → DEC14_REAL_DB_READONLY_VERIFICATION = PENDING_ADMINISTRATOR)
FULL_FUNCTIONAL_RETEST_READY = NO   (por estos 4 puntos y por las cuentas)
```

**Contraste con lo que sí cambió:** hoy el **cero explícito** en la recolección se sigue aceptando (RP-S1-01) y no se exige que la
recolección traiga «al menos una cantidad mayor que cero»; eso sigue esperando decisión.
---

## 5. Intervención EXACTA para el administrador (no ejecutada por este equipo)

Nada de lo siguiente lo ha ejecutado el equipo técnico: no hay SSH, ni credenciales, ni acceso a la base de pruebas, y **no se
buscaron**.

**(a) Cuentas `qa.*`.** Entregar por **canal seguro** cuentas `qa.*` con el rol y la unidad de negocio apropiados para
**Reproductoras–Producción** e **Incubadora** en la **empresa de pruebas**; o bien **restablecer las contraseñas `qa.*` en la base
de pruebas** del ambiente `avicola.soluciones-innova.net`. Ese restablecimiento **ya fue autorizado por la usuaria el 14-12-2026**
y su alcance es: **solo la base de pruebas**, **solo contraseñas**, y **tras comprobar que el aplicado del seed no crea datos**.
**No cubre producción.** Las contraseñas no se escriben en ningún documento ni commit.

**(b) Datos de prueba.** Confirmar que existen **plantas incubadoras y máquinas** cargadas (una planta sin incubadoras cargadas
en el maestro no podrá registrar cargas, `DEC-04`), **galpones** y **lotes de prueba** —datos que **no** sean de producción—.

**(c) Consulta de solo lectura de DEC-14 (§7).** Ejecutarla con una cuenta de lectura y devolver solo recuentos: razas existentes
y de qué línea/empresa; razas y fases creadas o editadas desde una cuenta de empresa (auditoría, módulo «masters», entidades
`breed` y `productivephase`); roles de empresa con `masters` de escritura.

**(d) Dominio antiguo.** Confirmar que **`avicola.globaldv.net` queda fuera de uso** y que **no se necesita corregir su proxy**:
la propietaria corrigió la URL del ambiente, no pidió reparar el host antiguo.
---

## 6. Pasos de verificación posteriores (a cargo del equipo técnico, ya con las cuentas)

1. **Paridad del día:** `bash scripts/verify_runtime_sha.sh https://avicola.soluciones-innova.net <sha de origin/develop del día>`
   (`DEPLOYMENT_PARITY = PASS`, `rc = 0`).
2. **Login con cada cuenta `qa.*`** entregada (rol y unidad de negocio correctos; sesión válida).
3. **RP-S1-05B en la pantalla:** peso promedio `-1`, `0`, `2,5` y **vacío**, en machos y hembras (y también el peso promedio de
   huevos). Esperado: `-1` no guarda y muestra «El peso promedio no puede ser negativo.»; `0` y `2,5` guardan; vacío guarda
   («peso desconocido», no se rellena con cero).
4. **HAT-S2-05 en la pantalla:** planta A / planta B en «Carga de Incubación» y en «Transferencia a Nacedora». Esperado: la lista
   de máquinas se filtra por la planta y la máquina elegida se **limpia** al cambiar de planta.
5. **Aislamiento entre empresas, con dos empresas de prueba:** un usuario de una empresa no ve ni usa plantas, máquinas, galpones
   ni lotes de la otra. (Yolinel **no** necesita probarlo: lo comprueba el equipo técnico.)

**Regla de seguridad para el futuro:** si algún día esta URL pasara a servir `main`, **no habría pruebas destructivas** y **no se
desplegaría `develop` sobre producción**. Hoy la URL sirve `develop` (UAT) y producción (`main`) no se toca.

---

## 7. Qué decirle a Yolinel, en una línea

La aplicación de pruebas **responde, es la correcta y ya tiene todas las correcciones**; para empezar su segunda revisión falta
únicamente que el administrador **entregue las cuentas de prueba por canal seguro** y confirme que los datos de prueba existen.
---

## 8. Compuertas — resumen en bloque

```text
PUBLIC_URL_ACCESSIBLE = YES
TLS_VALID = YES
ENVIRONMENT_IDENTIFIED = YES (UAT)
RUNTIME_SHA_VERIFIED = YES (029fcee, DEPLOYMENT_PARITY=PASS)
PUBLIC_CONTENT_VERIFIED = YES (huellas; ver FEATURE_FINGERPRINTS.md)
TECHNICAL_RETEST_READY = YES (condicionado a la entrega de cuentas)

OWNER_UAT_READY = NO
  ENVIRONMENT = UAT (YES)
  AUTHORIZED_TEST_ACCOUNTS = NO
  REQUIRED_FEATURES_DEPLOYED = YES
  TEST_DATA_AVAILABLE = NOT_VERIFIED
  RETEST_PACKAGE_READY = YES (paquetes actualizados)

FULL_FUNCTIONAL_RETEST_READY = NO (4 decisiones/datos pendientes + cuentas)
DOMAIN_DECISIONS_PENDING = 4
DEC14_REAL_DB_READONLY_VERIFICATION = PENDING_ADMINISTRATOR

HALLAZGOS_TOTAL = 13 · CORREGIDOS_Y_RETESTABLES = 13
PRODUCTION_URL = https://avicola.liderpollo.online (main 81ef5c7) — NO USAR PARA ESTA REVISIÓN; no tocada
LEGACY_URL = avicola.globaldv.net — fuera de uso; no necesita corrección de proxy
OWNER_ACCEPTED = NO
```
