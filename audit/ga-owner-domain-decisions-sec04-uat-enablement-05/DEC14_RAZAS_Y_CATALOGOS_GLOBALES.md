# DEC-14 · SEC-04-01 — Razas y catálogos globales de plataforma

**Fecha:** 22-12-2026 · **Tarea:** GA-OWNER-DOMAIN-DECISIONS-SEC04-UAT-ENABLEMENT-05 · **Base:** `develop` `8e6070b` (pruebas en `543d833`) · **Estado:** `SEC04_01 = OPEN` · `DEC14 = PENDING_OWNER_DECISION`

> Ninguna regla de este documento está ratificada ni implementada. No se modificó código de producto, ni base de datos, ni producción. Lo que se pide a la propietaria es una decisión de dominio; lo que se pide como autorización separada es una contención de seguridad mínima.

## 1. Resumen para la propietaria

- **Qué pasa hoy.** Las razas (por ejemplo «Ross 308») y las fases productivas son catálogos **compartidos por todas las empresas**: no pertenecen a ninguna. Pero el sistema trata su edición como la de cualquier otro maestro: **cualquier rol de empresa con permiso de maestros puede crear, renombrar o dar de baja una raza o una fase y el cambio lo ven todas las empresas**.
- **Qué NO pasa.** No se encontró lectura de datos sensibles de otra empresa por esta vía: lo único que viaja es el número de la línea genética a la que está ligada una raza. Las líneas genéticas, proveedores, vacunas, granjas, etc. sí están aislados (matriz de 86 casos en verde).
- **Gravedad.** **Alta en integridad y disponibilidad entre empresas** (escritura sobre un dato que usan todas); **baja en confidencialidad**. Exige estar autenticado y tener un rol con permiso de maestros: no es explotable de forma anónima. No hay evidencia de que haya ocurrido.
- **Qué se necesita.** (1) Una decisión de dominio (DEC-14): ¿las razas son solo de plataforma, o cada empresa puede tener las suyas? (2) Autorización para una **contención mínima** que no espere a esa decisión (sección 6).

## 2. Qué se investigó y qué se encontró (con evidencia)

| # | Pregunta del mandato | Respuesta verificada |
|---|---|---|
| 1 | ¿Es un catálogo global del sistema? | **Por diseño, sí**, pero la documentación se contradice. `audit/remediation/TENANT_RESOURCE_CLASSIFICATION.md` lo lista como `GLOBAL` («la raza Ross 308 es la misma para todos», sin filtro por empresa) y la guía de `verificar_catalogos_del_evento` (`backend/app/tenancy.py`) lo repite; la misma tabla lo clasifica también como «TENANT derivado vía genetic_lines». |
| 2 | ¿Existen razas específicas por empresa? | **No hay columna de empresa en razas** (`Breed` en `backend/app/masters/models.py` no tiene `company_id`). La única pertenencia posible es indirecta: `genetic_line_id` (opcional) hacia una línea genética, y las líneas sí tienen `company_id`. |
| 3 | ¿Cómo se relacionan con líneas genéticas y lotes? | `breeds.genetic_line_id` es opcional; `lots.breed_id` es una clave foránea opcional hacia razas. **El alta de lote no valida `breed_id`** (existencia, actividad ni dueño): `backend/app/lots/service.py` lo pasa tal cual, mientras que sí valida la línea genética. Lotes de varias empresas pueden apuntar a la misma raza. |
| 4 | ¿Quién puede crear, editar, desactivar o consultar? | El CRUD genérico (`register_crud`, `backend/app/masters/router.py`) exige solo `masters:read` / `create` / `update` / `delete`. No distingue autoridad global de empresa. Los roles de operación sembrados solo traen `masters:read`, pero los roles de empresa son configurables y `masters` es un módulo del catálogo: **un administrador de empresa que concede `masters:update` para que se editen granjas o galpones concede, sin saberlo, la edición de razas y fases de todo el sistema**. |
| 5 | ¿Qué ocurre con modificaciones que afectan lotes de varias empresas? | Renombrar una raza cambia lo que ven todas. La baja es lógica (`is_active=false`) y **el listado genérico no filtra por activo**, de modo que una raza dada de baja sigue apareciendo; la baja no avisa ni bloquea a las empresas que la usan. Cada escritura deja asiento de auditoría con la empresa del actor (`MasterService._auditar`), de modo que se puede reconstruir quién cambió qué. |
| 6 | ¿Existen autorizaciones globales diferenciadas? | **No para maestros.** Solo existe el comodín `("*","all")` en un rol de sistema (autoridad global). No hay un permiso especializado del tipo «administrar catálogos de plataforma». |
| 7 | ¿La interfaz y la API aplican los mismos permisos? | Sí, los mismos genéricos. La pantalla de maestros (`frontend/src/App.tsx`, entradas `breeds` y `productive-phases`) los trata como cualquier otro maestro editable; ninguna capa los trata como «de plataforma». |

## 3. Explotación demostrada (pruebas ejecutables, `backend/tests/test_sec04_01_shared_catalogs_05.py`)

Seis casos de **control** pasan hoy (un rol de solo lectura recibe 403 al escribir; ambas empresas ven la raza global; las líneas genéticas ajenas dan 404 en detalle, edición y baja; los catálogos de empresa ajenos dan 404; el alta ignora un `company_id` ajeno). Seis casos de **explotación** están marcados `xfail` estricto y **fallan hoy** (resultado observado con `--runxfail`):

| Acción desde un rol de la empresa A | Resultado hoy | Resultado esperado |
|---|---|---|
| Renombrar una raza compartida | `200`, y la empresa B ve el nombre nuevo | `403` |
| Dar de baja una raza compartida | `204` | `403` |
| Crear una raza compartida | `201`, visible para B | `403` |
| Editar una fase productiva | `200` | `403` |
| Dar de baja una fase productiva | `204` | `403` |
| Crear una raza colgada de la línea genética de B | `201` | rechazo |

Al aplicar la contención, esos seis casos pasarán de «falla esperada» a «pasa» y la prueba obligará a retirar la marca `xfail`.

## 4. Clasificación

`SEC04_01_CLASSIFICATION = ALTA (integridad y disponibilidad entre empresas) · BAJA (confidencialidad)` · `GLOBAL_OR_TENANT_CATALOG = GLOBAL por diseño documentado, tratado como de empresa por el código de escritura` · `CROSS_TENANT_READ = PERMITIDA por diseño (catálogo compartido), sin datos sensibles` · `CROSS_TENANT_WRITE = EXPLOTABLE (demostrada)`.

Alcance afectado: `breeds` y `productive_phases`. Otros catálogos sin `company_id` no se encontraron en el CRUD genérico; los 14 catálogos con empresa pasan la matriz.

## 5. Alternativas de dominio (DEC-14)

**A) Catálogo de plataforma, solo lectura para las empresas (recomendada si las empresas no crean razas propias).** Las razas y fases las administra únicamente la autoridad global (o un permiso global nuevo). Las empresas las leen y las usan en sus lotes. *Sin migración.* Riesgo: si hoy alguna empresa ha creado razas desde la pantalla, esa función desaparece; una raza que hoy cuelga de una línea genética de empresa debe revisarse.

**B) Razas propias de cada empresa.** Se agrega una empresa a la raza (por ejemplo, heredada de su línea genética) y se aíslan lectura y escritura como en granjas. *Migración aditiva con relleno.* Riesgo: «Ross 308» se duplica por empresa; las razas existentes sin línea no tienen dueño y habría que decidir a quién se asignan o si se replican.

**C) Híbrida: base de plataforma más razas propias (recomendada si las empresas necesitan razas propias).** Una columna de empresa opcional: vacía = raza de plataforma (solo lectura para las empresas, la administra la autoridad global); con valor = raza de esa empresa (la administra su empresa). Es el mismo patrón que ya usan las causas de mortalidad y de descarte (`SPEC 020 §6`, `RR-32`). *Migración aditiva sin relleno obligatorio:* todas las razas existentes quedan como de plataforma, que es lo que ven hoy todas las empresas. Riesgo: hay que definir quién puede crear razas de plataforma y cómo se evita el duplicado con razas propias.

**Recomendación.** Aplicar primero la contención de la sección 6 (vale para A, B y C). Después, **A si ninguna empresa necesita razas propias; C si alguna sí**. B se desaconseja por la duplicación. La decisión es de la propietaria; esta recomendación no es una aprobación.

**Las fases productivas** son un invariante del dominio (clasificadas `GLOBAL / PLATAFORMA`): se recomienda que sigan siendo de plataforma en cualquier alternativa.

## 6. Contención mínima autorizable (NO aplicada)

Se pide autorización expresa de la propietaria porque la primera medida **quita a los roles de empresa la posibilidad de crear o editar razas y fases**.

- **C-1 · Escritura reservada a la autoridad global.** En el CRUD genérico, alta, edición y baja de `breeds` y `productive_phases` exigen autoridad global (`403` para un rol de empresa); la lectura no cambia. Sin migración. Cinco de los seis casos `xfail` pasan a verde y se les retira la marca. Impacto: si hoy una empresa crea razas desde la pantalla, deja de poder hacerlo hasta que se ratifique A o C.
- **C-2 · Pertenencia de la línea genética.** Una raza solo puede colgarse de una línea genética visible para el actor (propia o compartida), con el mismo detalle neutro `BR-07` («no encontrado») que ya usan líneas, áreas y galpones. Sin migración. Corrige el sexto caso, que es un defecto de aislamiento **independiente** de la decisión de dominio.
- **C-3 (menor, opcional).** Que el alta de lote valide `breed_id` (existencia y no inactiva) con el mismo mensaje neutro. Se anota como mejora; no se pide ahora.

Cómo se verifica: retirar los `xfail`, ejecutar los doce casos de `test_sec04_01_shared_catalogs_05.py` y la matriz de 86 casos, regresión de los nueve archivos de aislamiento, y sensibilidad por mutación (quitar el guardián de escritura debe matar al menos cinco casos). Se publica solo en `develop`.

## 7. Qué debe comprobarse en la base real (consulta de solo lectura; no se tiene acceso desde esta tarea)

Lo ejecuta el administrador con una cuenta de lectura y devuelve solo recuentos, sin datos personales:

1. Cuántas razas existen y cuántas tienen línea genética; de estas, a qué empresa pertenece cada línea.
2. Qué razas y fases se crearon o se editaron desde una cuenta de empresa (tabla de auditoría, módulo «masters», entidades `breed` y `productivephase`, acciones de alta, edición y baja), con fecha. Sirve para saber si la brecha ya se usó.
3. Qué roles de empresa tienen `masters` con crear, editar o dar de baja (para dimensionar el impacto de C-1).

## 8. Decisión que se pide

| Pregunta | Opciones | Su respuesta |
|---|---|---|
| ¿Autoriza la contención C-1 y C-2 ahora? | Sí / Sí solo C-2 / No | ☐ |
| ¿Pueden las empresas tener razas propias? | No (→ A) / Sí (→ C) / Aún no se sabe (consultar sección 7) | ☐ |
| ¿Las fases productivas siguen siendo solo de plataforma? | Sí (recomendado) / No | ☐ |

Mientras no responda, `SEC04_01` permanece `OPEN`; si autoriza la contención y se aplica con pruebas, pasa a `CONTAINED`; solo `CLOSED` cuando se implemente el modelo ratificado.
