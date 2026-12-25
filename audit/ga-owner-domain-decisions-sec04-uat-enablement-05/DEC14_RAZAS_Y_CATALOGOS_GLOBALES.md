# DEC-14 · SEC-04-01 — Razas y catálogos globales de plataforma

**Fecha:** 22-12-2026 · **Tarea:** GA-OWNER-DOMAIN-DECISIONS-SEC04-UAT-ENABLEMENT-05 · **Base:** `develop` `8e6070b` (pruebas en `543d833`; contención en `c5685c7`, pruebas y evidencia en `af0a403`; seguimiento de frontend en `9215a09`; C-3 en `ab05da2`) · **Estado:** `SEC04_01 = CLOSED (modelo A)` · `DEC14 = RATIFIED_MODEL_A (25-12-2026)`

> Ninguna regla de dominio de este documento está ratificada. **La contención C-1 y C-2 sí fue autorizada por la propietaria el 22-12-2026 y está aplicada en `develop`** (sección 6); el 22-12-2026 se aplicaron además, sin necesidad de ratificación de dominio, **C-3** (`ab05da2`) y el **seguimiento en frontend** (`9215a09`). No se tocó la base de datos ni producción; no hay migraciones ni cambio de esquema. Lo único que sigue pendiente es el modelo definitivo A/B/C.
>
> **Ratificación del 25-12-2026 — DEC-14 = MODELO A.** La responsable técnica instruyó el 25-12-2026 ratificar, para cada ficha, **la opción recomendada de la ficha, sin volver a preguntar**. La recomendación de la sección 5 para DEC-14 es «**A si ninguna empresa necesita razas propias; C si alguna sí**», y **no consta ningún requisito de razas propias por empresa —ni en el repositorio ni en las especificaciones— ni el cliente ha pedido ninguna**. Por tanto se **RATIFICA el MODELO A**: las razas (`breeds`) y las fases productivas (`productive_phases`) son **catálogos de plataforma, de solo lectura para las empresas**, administrados únicamente por la autoridad global; las fases productivas siguen siendo de plataforma en cualquier caso. Este modelo es **exactamente el ya implementado y probado** por la contención C-1 (`c5685c7`), C-2, C-3 (`ab05da2`) y el seguimiento de frontend (`9215a09`): **no hay cambio de código ni migración** (la cabeza Alembic sigue en `k6f7a8b9c0d1`, rutas 244, tablas 65). Verificación de cierre sobre `HEAD` `5cb6015be20f7bb1cd4dc93f105165639f146329`: `test_sec04_01_shared_catalogs_05.py` + `test_sec04_01_c3_lot_breed_05.py` + `test_tenancy_catalog_matrix_05.py` = **117 passed** (`S30-dec14-modeloA-verificacion.log`). Con ello **`SEC04_01` pasa de `CONTAINED` a `CLOSED (modelo A)`**. Reservas registradas, **no bloqueantes**, al final de este documento y en la sección 8.

## 1. Resumen para la propietaria

- **Qué pasa hoy.** Las razas (por ejemplo «Ross 308») y las fases productivas son catálogos **compartidos por todas las empresas**: no pertenecen a ninguna. Pero el sistema trata su edición como la de cualquier otro maestro: **cualquier rol de empresa con permiso de maestros puede crear, renombrar o dar de baja una raza o una fase y el cambio lo ven todas las empresas**.
- **Qué NO pasa.** No se encontró lectura de datos sensibles de otra empresa por esta vía: lo único que viaja es el número de la línea genética a la que está ligada una raza. Las líneas genéticas, proveedores, vacunas, granjas, etc. sí están aislados (matriz de 86 casos en verde).
- **Gravedad.** **Alta en integridad y disponibilidad entre empresas** (escritura sobre un dato que usan todas); **baja en confidencialidad**. Exige estar autenticado y tener un rol con permiso de maestros: no es explotable de forma anónima. No hay evidencia de que haya ocurrido.
- **Qué se necesita.** (1) Una decisión de dominio (DEC-14): ¿las razas son solo de plataforma, o cada empresa puede tener las suyas? — **resuelta el 25-12-2026: modelo A** —; (2) Autorización para una **contención mínima** que no espere a esa decisión (sección 6) — **ya autorizada y aplicada el 22-12-2026**.

## 2. Qué se investigó y qué se encontró (con evidencia)

| # | Pregunta del mandato | Respuesta verificada |
|---|---|---|
| 1 | ¿Es un catálogo global del sistema? | **Por diseño, sí**, pero la documentación se contradice. `audit/remediation/TENANT_RESOURCE_CLASSIFICATION.md` lo lista como `GLOBAL` («la raza Ross 308 es la misma para todos», sin filtro por empresa) y la guía de `verificar_catalogos_del_evento` (`backend/app/tenancy.py`) lo repite; la misma tabla lo clasifica también como «TENANT derivado vía genetic_lines». |
| 2 | ¿Existen razas específicas por empresa? | **No hay columna de empresa en razas** (`Breed` en `backend/app/masters/models.py` no tiene `company_id`). La única pertenencia posible es indirecta: `genetic_line_id` (opcional) hacia una línea genética, y las líneas sí tienen `company_id`. |
| 3 | ¿Cómo se relacionan con líneas genéticas y lotes? | `breeds.genetic_line_id` es opcional; `lots.breed_id` es una clave foránea opcional hacia razas. **El alta de lote validaba `breed_id` solo por la clave foránea**: `backend/app/lots/service.py` lo pasaba tal cual (un id inexistente daba `500` y una raza dada de baja se aceptaba), mientras que sí validaba la línea genética. **Corregido por C-3 el 22-12-2026** (`ab05da2`): la raza debe existir y estar vigente al crear el lote y al cambiarla, con `400 BR-07` (sección 6). Lotes de varias empresas pueden apuntar a la misma raza. |
| 4 | ¿Quién puede crear, editar, desactivar o consultar? | El CRUD genérico (`register_crud`, `backend/app/masters/router.py`) exige solo `masters:read` / `create` / `update` / `delete`. No distingue autoridad global de empresa. Los roles de operación sembrados solo traen `masters:read`, pero los roles de empresa son configurables y `masters` es un módulo del catálogo: **un administrador de empresa que concede `masters:update` para que se editen granjas o galpones concedía, sin saberlo, la edición de razas y fases de todo el sistema** (cerrado por C-1 el 22-12-2026: `breeds` y `productive_phases` exigen autoridad global). |
| 5 | ¿Qué ocurre con modificaciones que afectan lotes de varias empresas? | Renombrar una raza cambia lo que ven todas. La baja es lógica (`is_active=false`) y **el listado genérico no filtra por activo**, de modo que una raza dada de baja sigue apareciendo; la baja no avisa ni bloquea a las empresas que la usan. Cada escritura deja asiento de auditoría con la empresa del actor (`MasterService._auditar`), de modo que se puede reconstruir quién cambió qué. |
| 6 | ¿Existen autorizaciones globales diferenciadas? | **No para maestros.** Solo existe el comodín `("*","all")` en un rol de sistema (autoridad global). No hay un permiso especializado del tipo «administrar catálogos de plataforma». |
| 7 | ¿La interfaz y la API aplican los mismos permisos? | Sí, los mismos genéricos. La pantalla de maestros (`frontend/src/pages/masters/MasterListPage.tsx`, entradas `breeds` y `productive-phases`) los trataba como cualquier otro maestro editable; **tras C-1 la API los reserva a la autoridad global, y el seguimiento en frontend quedó aplicado el 22-12-2026 (commit `9215a09`)**: para quien no es SuperAdmin esas dos entidades se muestran de solo lectura, sin Nuevo/Editar/Desactivar/Reactivar y con un aviso i18n es/en. El backend sigue siendo la fuente de verdad (`403`). |

## 3. Explotación demostrada (pruebas ejecutables, `backend/tests/test_sec04_01_shared_catalogs_05.py`)

Seis casos de **control** pasaban ya (un rol de solo lectura recibe 403 al escribir; ambas empresas ven la raza global; las líneas genéticas ajenas dan 404 en detalle, edición y baja; los catálogos de empresa ajenos dan 404; el alta ignora un `company_id` ajeno). Seis casos de **explotación** estaban marcados `xfail` estricto y **fallaban** (resultado observado con `--runxfail`):

| Acción desde un rol de la empresa A | Resultado antes de la contención | Resultado esperado |
|---|---|---|
| Renombrar una raza compartida | `200`, y la empresa B ve el nombre nuevo | `403` |
| Dar de baja una raza compartida | `204` | `403` |
| Crear una raza compartida | `201`, visible para B | `403` |
| Editar una fase productiva | `200` | `403` |
| Dar de baja una fase productiva | `204` | `403` |
| Crear una raza colgada de la línea genética de B | `201` | rechazo |

**Estado tras la contención (22-12-2026).** Los seis casos de explotación **pasan** con la marca `xfail` retirada: la suite `backend/tests/test_sec04_01_shared_catalogs_05.py` tiene **23 casos, todos en verde y sin `xfail`** (commit `af0a403`). La matriz de 14 catálogos de empresa sigue en 86 casos en verde, la mutación sobre `masters/service.py` da 8 de 8 KILLED y los 14 archivos de aislamiento y maestros quedan en verde. La lectura no cambia: ambas empresas siguen viendo razas y fases.

## 4. Clasificación

`SEC04_01_CLASSIFICATION = ALTA (integridad y disponibilidad entre empresas) · BAJA (confidencialidad)` · `GLOBAL_OR_TENANT_CATALOG = GLOBAL por diseño documentado, tratado como de empresa por el código de escritura hasta la contención` · `CROSS_TENANT_READ = PERMITIDA por diseño (catálogo compartido), sin datos sensibles` · `CROSS_TENANT_WRITE = EXPLOTABLE (demostrada) y CERRADA por C-1/C-2 desde el 22-12-2026 (commit c5685c7)` · `SEC04_01_C3 = APLICADA el 22-12-2026 (commit ab05da2)` · `DEC14 = RATIFIED_MODEL_A (25-12-2026)` · `SEC04_01 = CLOSED (modelo A)`.

Alcance afectado: `breeds` y `productive_phases`. Otros catálogos sin `company_id` no se encontraron en el CRUD genérico; los 14 catálogos con empresa pasan la matriz.

## 5. Alternativas de dominio (DEC-14)

**A) Catálogo de plataforma, solo lectura para las empresas (recomendada si las empresas no crean razas propias).** Las razas y fases las administra únicamente la autoridad global (o un permiso global nuevo). Las empresas las leen y las usan en sus lotes. *Sin migración.* Riesgo: si hoy alguna empresa ha creado razas desde la pantalla, esa función desaparece; una raza que hoy cuelga de una línea genética de empresa debe revisarse.

**B) Razas propias de cada empresa.** Se agrega una empresa a la raza (por ejemplo, heredada de su línea genética) y se aíslan lectura y escritura como en granjas. *Migración aditiva con relleno.* Riesgo: «Ross 308» se duplica por empresa; las razas existentes sin línea no tienen dueño y habría que decidir a quién se asignan o si se replican.

**C) Híbrida: base de plataforma más razas propias (recomendada si las empresas necesitan razas propias).** Una columna de empresa opcional: vacía = raza de plataforma (solo lectura para las empresas, la administra la autoridad global); con valor = raza de esa empresa (la administra su empresa). Es el mismo patrón que ya usan las causas de mortalidad y de descarte (`SPEC 020 §6`, `RR-32`). *Migración aditiva sin relleno obligatorio:* todas las razas existentes quedan como de plataforma, que es lo que ven hoy todas las empresas. Riesgo: hay que definir quién puede crear razas de plataforma y cómo se evita el duplicado con razas propias.

**Recomendación.** Aplicar primero la contención de la sección 6 (vale para A, B y C) — **ya aplicada el 22-12-2026**. Después, **A si ninguna empresa necesita razas propias; C si alguna sí**. B se desaconseja por la duplicación. La decisión es de la propietaria; esta recomendación no es una aprobación.

**Las fases productivas** son un invariante del dominio (clasificadas `GLOBAL / PLATAFORMA`): se recomienda que sigan siendo de plataforma en cualquier alternativa.

**RATIFICADO EL 25-12-2026 (opción recomendada, sin volver a preguntar): MODELO A.** Sin requisito de razas propias por empresa y sin petición del cliente, la recomendación se aplica tal cual: **A** —razas y fases de plataforma, de solo lectura para las empresas—. El **modelo C** (columna opcional `company_id` en razas, migración aditiva sin relleno obligatorio, vacío = plataforma) queda como **alternativa NO implementada** que podría añadirse de forma aditiva sin deshacer A; **B** se desaconseja y no se implementa. Como el modelo A es **lo ya implementado** por C-1/C-2/C-3 y el seguimiento de frontend, **no hay cambio de código ni migración**.

## 6. Contención mínima (C-1, C-2 y C-3 APLICADAS; seguimiento de frontend aplicado)

La contención requería autorización expresa de la propietaria porque la primera medida **quita a los roles de empresa la posibilidad de crear o editar razas y fases**. **Fue autorizada y aplicada el 22-12-2026 en `develop`** (implementación `c5685c793947c4f12d3fad4ef1e4eb62a49cc897`; pruebas y evidencia `af0a403210d15953a243cce75bec80ee8bec8423`). El 22-12-2026 se aplicaron además, sin necesidad de ratificación de dominio, **C-3** (`ab05da2`) y el **seguimiento en frontend** (`9215a09`).

- **C-1 · APLICADA · Escritura reservada a la autoridad global.** En `backend/app/masters/service.py`, la constante `_CATALOGOS_SOLO_AUTORIDAD_GLOBAL` `{breeds, productive_phases}` y `_exigir_autoridad_global()` devuelven `403` en alta, edición y baja si el actor no es autoridad global, **antes** de resolver la fila; la lectura no cambia. Sin migración. Los casos correspondientes pasan a verde con el `xfail` retirado. Impacto vigente: un rol de empresa que antes editaba razas o fases ahora recibe `403`. **Seguimiento en frontend APLICADO el 22-12-2026 (commit `9215a09`)**: `frontend/src/pages/masters/MasterListPage.tsx` muestra `breeds` y `productive-phases` de solo lectura a quien no es SuperAdmin —sin Nuevo/Editar/Desactivar/Reactivar— con aviso i18n es/en (`frontend/public/locales/{es,en}/translation.json`); el backend sigue siendo la fuente de verdad. Evidencia: prueba nueva de 4 casos (`sec0401.globalCatalogsReadOnly.test.tsx`, RED 2 fallos → GREEN 4) y frontend completo 139 archivos / 868 pruebas en verde, `tsc -b` y `vite build` limpios (`F1-frontend-global-readonly.log`).
- **C-2 · APLICADA · Pertenencia de la línea genética.** `_verificar_linea_genetica` valida, para razas, que la línea genética sea visible para el actor mediante `verificar_catalogo_de_empresa`, con el mismo detalle neutro `BR-07` («no encontrado») que ya usan líneas, áreas y galpones. Sin migración. Corrige el defecto de aislamiento **independiente** de la decisión de dominio. **Limitación conocida (OD-14.d), sin cambios:** la autoridad global sin empresa seleccionada solo admite líneas de plataforma; y sin empresa seleccionada puede crear razas y fases, pero un `PUT`/`DELETE` le responde `404` por el filtro de inquilino *fail-closed* preexistente; ampliar `_CONTROL_GLOBAL` toca una superficie certificada de OD-14 y queda como decisión.
- **C-3 · APLICADA el 22-12-2026 (commit `ab05da2d191a178dc54121e5793432280344479a`) · La raza del lote debe existir y estar vigente.** En `backend/app/lots/service.py`, crear un lote con un `breed_id` inexistente responde `400 BR-07` «Raza no encontrado» (antes `500` por clave foránea) y con una raza dada de baja `400 BR-07` «Raza inactiva» (antes se aceptaba). Al cambiarla, la semántica `OD-21` se respeta: reenviar el mismo id, omitirlo o ponerlo a `null` no valida; la historia se conserva. `breeds` es catálogo global (sin `company_id`), así que la comprobación es directa y no por `verificar_catalogo_de_empresa`. **Sin regla de dominio nueva** (no cruza raza-línea ni raza-empresa) y sin migración; el cutover no pasa por esa ruta (usa `Lot(...)` directo y resuelve la raza por nombre). Evidencia: 8 casos nuevos en `backend/tests/test_sec04_01_c3_lot_breed_05.py` (RED 4 fallos → GREEN 8), 50 archivos de lotes y aislamiento en verde y mutación M1..M6 **6/6 KILLED** (`C3-targeted.log`, `C3-mutaciones.log`).

Cómo se verificó: `xfail` retirados, `test_sec04_01_shared_catalogs_05.py` con **23 casos en verde y sin `xfail`**, matriz de 14 catálogos con 86 casos en verde, mutación sobre `masters/service.py` con **8 de 8 KILLED** (M5 se cerró con una prueba de `403` sobre un id inexistente) y 14 archivos de aislamiento y maestros en verde. Se publicó solo en `develop`. La regresión completa del backend con C-1/C-2 está en verde (`S8-regresion-completa-c1c2.log`) y **tras C-3 también** (`S9-regresion-completa-c3.log`: PASS, arnés completo, 2366 passed, 60 skipped, 0 failed, 0 errores, 35 min 51 s, sobre `ab05da2` con producto idéntico; = las 2358 previas + las 8 de C-3).

## 7. Qué debe comprobarse en la base real (consulta de solo lectura; no se tiene acceso desde esta tarea)

Lo ejecuta el administrador con una cuenta de lectura y devuelve solo recuentos, sin datos personales:

1. Cuántas razas existen y cuántas tienen línea genética; de estas, a qué empresa pertenece cada línea.
2. Qué razas y fases se crearon o se editaron desde una cuenta de empresa (tabla de auditoría, módulo «masters», entidades `breed` y `productivephase`, acciones de alta, edición y baja), con fecha. Sirve para saber si la brecha ya se usó.
3. Qué roles de empresa tienen `masters` con crear, editar o dar de baja (para dimensionar el impacto de C-1).

## 8. Decisión que se pide

| Pregunta | Opciones | Su respuesta |
|---|---|---|
| ¿Autoriza la contención C-1 y C-2 ahora? | Sí / Sí solo C-2 / No | ☑ **Sí** — autorizada y aplicada el 22-12-2026 (`c5685c7`, pruebas `af0a403`) |
| ¿Pueden las empresas tener razas propias? | No (→ A) / Sí (→ C) / Aún no se sabe (consultar sección 7) | ☑ **No (→ A)** — por instrucción de la responsable técnica del **25-12-2026** (la opción recomendada de la ficha, sin volver a preguntar): **no hay ningún requisito de razas propias por empresa** en el repositorio ni en las especificaciones y el cliente no ha pedido ninguna. Reservas registradas y no bloqueantes: véase abajo |
| ¿Las fases productivas siguen siendo solo de plataforma? | Sí (recomendado) / No | ☑ **Sí** — de plataforma en cualquier caso, como recomienda la sección 5 |

`SEC04_01` está **`CLOSED (modelo A)`** desde el 25-12-2026: el modelo ratificado —**A**, razas y fases como catálogos de plataforma de solo lectura para las empresas, administrados únicamente por la autoridad global— es **exactamente el ya implementado y probado** por la contención C-1 (`c5685c7`), C-2, C-3 (`ab05da2`) y el seguimiento de frontend (`9215a09`), así que **no hubo cambio de código ni migración**. Verificación de cierre sobre `HEAD` `5cb6015be20f7bb1cd4dc93f105165639f146329`: `test_sec04_01_shared_catalogs_05.py` + `test_sec04_01_c3_lot_breed_05.py` + `test_tenancy_catalog_matrix_05.py` = **117 passed** (`S30-dec14-modeloA-verificacion.log`); la cabeza Alembic sigue en `k6f7a8b9c0d1`, rutas 244 y tablas 65.

**Reservas registradas (NO bloqueantes).**

- **(a) Consulta de solo lectura a la base real (sección 7).** Sigue **pendiente del administrador**: no se tiene acceso desde esta tarea. Falta saber cuántas razas existen y de qué línea/empresa, qué razas y fases se crearon o editaron desde una cuenta de empresa y qué roles de empresa tienen `masters` de escritura. No bloquea ni el modelo A ni el cierre, porque el modelo A es el estado ya vigente y probado.
- **(b) Razas propias en el futuro.** Si alguna vez una empresa necesita razas propias, el **modelo C** (columna opcional `company_id` en razas, migración aditiva sin relleno, vacío = plataforma) se puede añadir de forma **aditiva sin deshacer A**. Queda como **alternativa NO implementada**.
- **(c) Limitación OD-14.d, sin cambios.** La autoridad global **sin empresa seleccionada** recibe `404` en `PUT`/`DELETE` de razas y fases por el filtro de inquilino *fail-closed* preexistente; ampliar `_CONTROL_GLOBAL` toca una superficie certificada de OD-14 y queda como decisión.
- **Pendiente de B: desaconsejada, no implementada.**
