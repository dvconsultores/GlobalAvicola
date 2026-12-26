# SECURITY VERIFICATION — GA-CORRECT-URL-RUNTIME-CERTIFICATION-AND-OWNER-UAT-GATE-06

**Tarea:** `GA-CORRECT-URL-RUNTIME-CERTIFICATION-AND-OWNER-UAT-GATE-06` · **Fecha:** 25-12-2026 · **Proyecto:** Global Avícola ·
**URL vigente:** `https://avicola.soluciones-innova.net/login` (UAT) · **SHA servido:** `029fceedd2cf85fd0a39d3673cc920c530c49d5c` (develop) ·
**Producción:** `https://avicola.liderpollo.online` (main `81ef5c7`), **no tocada**.

**Naturaleza de este documento.** Certificación **honesta** del aislamiento multiempresa y de **DEC-14**. Cada comprobación se
clasifica en una de dos categorías, sin mezclarlas:

- `LOCAL_SUITE_PASS` — cubierta por la **suite certificada del repositorio**, ejecutada sobre el **mismo código** que corre en UAT
  (el código no cambió entre `5cb6015` y `029fcee`: `git diff 5cb6015 029fcee -- backend/ frontend/ e2e/` es vacío;
  `DIFF_5CB6015_A_029FCEE_EN_CODIGO = VACÍA`).
- `PUBLIC_RUNTIME_NOT_EXERCISED` — **no ejercitada en el ambiente público**, porque **no hay cuentas de prueba** disponibles
  (no se restablecieron claves; no se abrió ninguna sesión).

`ENVIRONMENT`, `DEPLOYMENT_PARITY=PASS` y las mediciones públicas de hoy están en `ENVIRONMENT_IDENTITY.md`,
`RUNTIME_VERIFICATION.md` y `FEATURE_FINGERPRINTS.md` de esta misma carpeta.

---

## 1. Por qué no se ejercitó ninguna pantalla ni endpoint con sesión

No se dispone de cuentas de prueba (`qa.*`). Su restablecimiento fue **autorizado por la usuaria el 14-12-2026** «cuando UAT vuelva
a responder», pero requiere **acceso a la base de pruebas**, que este equipo **no tiene**: no hay SSH ni credenciales, y **no se
buscaron**. Por tanto, en esta tarea:

```text
PASSWORDS_RESET = NO       (sin acceso a la base de pruebas; no se intentó obtener)
SESSION_EXERCISED = NO     (ninguna pantalla ni endpoint con sesión)
QA_ACCOUNTS_AVAILABLE = NO
```

Lo que **sí** se midió hoy sin credenciales (solo lectura; ver `RUNTIME_VERIFICATION.md` §4):

| Medición pública de hoy (25-12-2026) | Resultado | Lectura |
|---|---|---|
| `GET /api/v1/operations` sin token | `401` | La API exige autenticación |
| `GET /api/v1/masters/breeds` sin token | `401` | La API exige autenticación |
| `GET /openapi.json` | HTML de la SPA | La documentación de la API **no** es pública |
| `GET /docs` | HTML de la SPA | La documentación de la API **no** es pública |

```text
PUBLIC_API_REQUIRES_AUTH = YES   (401 en los dos endpoints de control)
API_DOCS_PUBLICA = NO            (/openapi.json y /docs devuelven la SPA)
PUBLIC_RUNTIME_TENANCY_CHECK = NOT_EXERCISED   (sin sesión no hay forma de probar el aislamiento en el ambiente público)
```

---

## 2. Política de aislamiento: el filtro visual NO es la única defensa

La defensa es **del servidor**. El backend rechaza los identificadores de otra empresa con el código **`BR-07`** y el mensaje
neutro «`<recurso> no encontrado`», de modo que lo ajeno se comporta como **inexistente** (anti-enumeración): no distingue «no
existe» de «no es tuyo».

Evidencia en el repositorio (leída hoy, no reinterpretada):

- `backend/app/tenancy.py`: `verificar_pertenencia(db, modelo, recurso_id, company_id, etiqueta)`. Si `company_id` es nulo,
  **falla cerrado** (`raise BusinessRuleViolation(f"{etiqueta} no encontrado", "BR-07")`); con empresa añade
  `modelo.company_id == company_id` —o, para los maestros **derivados**, resuelve la pertenencia por su padre
  (`houses.farm_id`, `incubators/hatchers.hatchery_id`)—. Su docstring lo declara principio de diseño:
  «`LIST FILTERING ≠ TENANT DATA INTEGRITY`; `READ ISOLATION ≠ WRITE ISOLATION`», y lo sitúa como punto único: «una regla de
  aislamiento aplicada en un sitio y ausente en otro no es una regla, es una casualidad».
- `backend/app/masters/service.py`: `MasterService._apply_company_filter` acota **la consulta** (listado, búsqueda y total de
  paginación) al inquilino del actor; el filtro `_INQUILINO_POR_PADRE` (commit `6c1ff5b`) acota `incubators`, `hatchers` y
  `houses` por la empresa de su **padre** (planta / granja), porque esos tres modelos no declaran `company_id`.

Por tanto: aunque la interfaz acote listas y selectores (seguimiento de frontend `1c60d5c` para HAT-S2-05 y `9215a09` para
DEC-14), **el filtro visual no es la única defensa**; el servidor rechaza por sí mismo el id ajeno con `BR-07`
(`<recurso> no encontrado`) y, en los maestros genéricos, con `404` (no `403`) en detalle, edición y baja.

```text
BACKEND_REJECTS_FOREIGN_IDS = YES   (backend/app/tenancy.py → BR-07 «<recurso> no encontrado»)
VISUAL_FILTER_IS_NOT_THE_ONLY_DEFENSE = YES
ANTI_ENUMERATION = YES              (lo ajeno = «no encontrado» / 404, nunca 403)
FAIL_CLOSED_SIN_EMPRESA = YES       (company_id nulo → BR-07; OD-14.d)
```

---

## 3. Matriz por tipo de maestro y por superficie

Superficies evaluadas: **listado**, **búsqueda** (`?search=`), **paginación** (`limit`/`skip`, `X-Total-Count`), **detalle** por
id, **selección** (endpoint anidado por padre `/masters/hatcheries/{id}/incubators`, `/masters/hatcheries/{id}/hatchers`,
`/masters/farms/{id}/houses`, y el uso del id en el alta de una operación) y **creación de operaciones por ID de otra empresa**.

Todas las celdas se clasifican `LOCAL_SUITE_PASS` (prueba local certificada sobre el código que corre en UAT) y
`PUBLIC_RUNTIME_NOT_EXERCISED` (no ejercitada en el ambiente público, sin sesión).
### 3.1 `incubator_plants` (plantas incubadoras — `hatcheries`, **sí** tiene `company_id`)

| Superficie | Prueba que la cubre | Qué comprueba (leído en el archivo) | Local | Runtime público |
|---|---|---|---|---|
| Listado | `backend/tests/test_tenancy_catalog_matrix_05.py::test_lista_de_cada_empresa_solo_trae_lo_suyo` (`hatcheries` es uno de los 14 catálogos) | El listado de A trae la fila de A y ninguna de B, y al revés; el nombre ajeno no viaja en la respuesta | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Búsqueda | `test_tenancy_catalog_matrix_05.py::test_busqueda_exacta_no_encuentra_la_ajena` | Con el nombre exacto de la fila ajena: `[]`, nombre ausente y `X-Total-Count == 0` | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Paginación | `backend/tests/test_master_tenant_isolation.py::test_el_filtro_de_maestros_precede_a_la_paginacion` + recuento de la búsqueda en la matriz | El filtro de empresa se aplica **antes** de paginar; el total no delata filas ajenas | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Detalle | `test_tenancy_catalog_matrix_05.py::test_detalle_por_id_ajeno_da_404` | `GET /masters/hatcheries/{id_ajeno}` → `404` (no `403`) en los dos sentidos | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Edición / baja | `::test_actualizar_id_ajeno_da_404_y_no_cambia`, `::test_baja_id_ajeno_da_404_y_no_cambia` | `PUT`/`DELETE` sobre lo ajeno → `404`; la fila de B intacta y activa (comprobado por SQL) | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Alta con `company_id` ajeno | `::test_alta_con_company_id_ajeno_no_deja_fila_en_b` | La empresa la resuelve el servidor (`R-196`/`R-50`); no queda fila en B | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Selección (anidada por planta) | `backend/tests/test_od14_productive_surfaces.py::test_s08_*`; `test_uat_breeder_hatchery_s2_masters_tenancy.py::test_incubadoras_por_planta_de_planta_ajena_da_404` | La planta ajena es inexistente (`404`) en las rutas anidadas; el actor sin empresa tampoco lista | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Operación con ID de otra empresa | `backend/tests/test_master_reference_tenancy.py::test_r179_08_09_la_incubadora_y_su_maquina_ajenas_se_deniegan` | `hatchery_params` con la planta de B → `BR-07`; el evento **no** se archiva | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |

> **Honradez (paginación de `hatcheries`).** La paginación **explícita** (30 filas ajenas + 2 propias, `X-Total-Count` y recorrido
> de páginas) está escrita **por recurso** para los tres maestros derivados (`test_tenancy_masters_certification_04.py`,
> `test_cert04_el_total_y_las_paginas_ignoran_las_filas_ajenas` × `incubators`/`hatchers`/`houses`). Para `hatcheries` **no se
> localizó** una prueba de paginación explícita dedicada; sí la de «el filtro precede a la paginación»
> (`test_master_tenant_isolation.py`). Se documenta la cobertura **medida**.
### 3.2 `incubator_machines` (`incubators`, sin `company_id`: es de la empresa de **su planta**)

| Superficie | Prueba que la cubre | Qué comprueba | Local | Runtime público |
|---|---|---|---|---|
| Listado | `test_uat_breeder_hatchery_s2_masters_tenancy.py::test_listado_de_incubadoras_solo_de_la_empresa_del_actor` y `test_tenancy_masters_certification_04.py::test_cert04_listado_de_cada_empresa_solo_trae_lo_suyo` (×3, **ambos sentidos**) | La incubadora es de la empresa de su planta, no una fila sin inquilino; la de B ausente y su nombre no viaja | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Búsqueda | `test_tenancy_masters_certification_04.py::test_cert04_la_busqueda_no_encuentra_la_fila_ajena` | `?search=` con texto que casa la fila ajena no la devuelve | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Paginación | `…_04.py::test_cert04_el_total_y_las_paginas_ignoran_las_filas_ajenas` | 30 filas de B + 2 de A: `X-Total-Count == 2`; ninguna página trae filas de B; B ve sus 30 | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Detalle / edición / baja | `test_uat_…_masters_tenancy.py::test_detalle_edicion_y_baja_de_incubadora_ajena_dan_404`; `…_04.py::test_cert04_detalle_de_la_fila_ajena_da_404_en_ambos_sentidos` | `GET`/`PUT`/`DELETE` sobre la incubadora ajena → `404`; la fila de B no cambia ni se da de baja | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Selección (por planta / SuperAdmin) | `test_uat_…_masters_tenancy.py::test_incubadoras_por_planta_de_planta_ajena_da_404`; `test_od14_productive_surfaces.py::test_s08_*`; `…_04.py::test_cert04_superadmin_*` | `404` con planta ajena; autoridad global sin contexto → 0 filas / `404`; situada en A solo A y en B solo B | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Alta bajo padre ajeno | `…_04.py::test_cert04_post_bajo_padre_ajeno_se_rechaza_y_no_deja_fila` | Crear la máquina bajo una planta ajena se rechaza y **no deja fila** (`R-59`) | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Claim de empresa en el token | `…_04.py::test_cert04_usuario_normal_no_cambia_de_empresa_con_el_claim` | `R-48`: el claim `company_id` de un usuario normal no mueve su empresa | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Operación con máquina ajena | `test_master_reference_tenancy.py::test_r179_08_09_la_incubadora_y_su_maquina_ajenas_se_deniegan` | `hatchery_params[].incubator_id` de B → `BR-07`, sin archivar evento | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Control positivo | `…_masters_tenancy.py::test_control_positivo_el_actor_opera_sus_propias_maquinas`; `…_04.py::test_cert04_control_positivo_la_operacion_con_ids_propios_se_acepta` | Con ids propios sí se abre, edita y opera (prueba del montaje) | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
### 3.3 `hatcher_machines` (`hatchers`, sin `company_id`: es de la empresa de **su planta**)

| Superficie | Prueba que la cubre | Qué comprueba | Local | Runtime público |
|---|---|---|---|---|
| Listado | `test_uat_…_masters_tenancy.py::test_listado_de_nacedoras_solo_de_la_empresa_del_actor`; `…_04.py::test_cert04_listado_de_cada_empresa_solo_trae_lo_suyo` | Simétrico a `incubators`: la nacedora de B ausente y su nombre no viaja | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Búsqueda | `test_tenancy_masters_certification_04.py::test_cert04_la_busqueda_no_encuentra_la_fila_ajena` | `?search=` no abre puerta lateral | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Paginación | `…_04.py::test_cert04_el_total_y_las_paginas_ignoran_las_filas_ajenas` | Total y páginas acotados a la empresa del actor | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Detalle / edición / baja | `test_uat_…_masters_tenancy.py::test_detalle_edicion_y_baja_de_nacedora_ajena_dan_404`; `…_04.py::test_cert04_detalle_de_la_fila_ajena_da_404_en_ambos_sentidos` | `404` en los tres verbos; la nacedora de B intacta y activa | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Selección (por planta) | `test_uat_…_masters_tenancy.py::test_nacedoras_por_planta_devuelve_solo_las_de_esa_planta` (`GET /masters/hatcheries/{id}/hatchers`; planta ajena → `404`) | El endpoint hermano devuelve solo las nacedoras de esa planta y la planta de B es inexistente | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Alta bajo padre ajeno | `…_04.py::test_cert04_post_bajo_padre_ajeno_se_rechaza_y_no_deja_fila` | Se rechaza y no deja fila | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Operación con nacedora ajena | `test_tenancy_masters_certification_04.py::test_cert04_operacion_con_nacedora_de_otra_empresa_da_br07` | `BR-07` «nacedora de la empresa B»; sin fila de evento archivada | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |

> **Cobertura no encontrada (honestidad).** La ruta `/masters/hatcheries/{id}/hatchers` **no** tiene prueba propia de
> SuperAdmin/autoridad global; ya estaba registrado como hueco en
> `audit/ga-breeder-hatchery-owner-decisions-uat-recovery-04/CERTIFICACION_AISLAMIENTO_MAESTROS.md` §5 («La ruta anidada de
> nacedoras no tiene prueba de SuperAdmin propia —sí las de galpones e incubadoras en `test_od14_productive_surfaces.py`—»).
> No se amplió cobertura en esta tarea documental.
### 3.4 `poultry_houses` (galpones — `houses`, sin `company_id`: es de la empresa de **su granja**)

| Superficie | Prueba que la cubre | Qué comprueba | Local | Runtime público |
|---|---|---|---|---|
| Listado | `backend/tests/test_uat_breeder_hatchery_s2_houses_tenancy.py::test_listado_de_galpones_solo_de_la_empresa_del_actor`; `…_04.py::test_cert04_listado_de_cada_empresa_solo_trae_lo_suyo` | El galpón es de la empresa de su granja, no una fila sin inquilino | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Búsqueda | `test_tenancy_masters_certification_04.py::test_cert04_la_busqueda_no_encuentra_la_fila_ajena` | `?search=` no devuelve la fila ajena | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Paginación | `…_04.py::test_cert04_el_total_y_las_paginas_ignoran_las_filas_ajenas` | Total y páginas sin filas ajenas | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Detalle / edición / baja | `test_uat_…_houses_tenancy.py::test_detalle_edicion_y_baja_de_galpon_ajeno_dan_404`; `…_04.py::test_cert04_detalle_de_la_fila_ajena_da_404_en_ambos_sentidos` | `404` en los tres verbos; el galpón de B sigue activo y con su nombre | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Selección (por granja) | `test_od14_productive_surfaces.py::test_s07_control_el_actor_ve_su_granja_y_no_la_ajena`, `::test_s07_la_autoridad_global_sin_contexto_no_lista_galpones` | `GET /masters/farms/{id}/houses`: granja ajena → `404`; la autoridad global sin contexto tampoco lista | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Alta bajo padre ajeno | `…_04.py::test_cert04_post_bajo_padre_ajeno_se_rechaza_y_no_deja_fila`; `test_od14_…::test_ac26_la_autoridad_global_sin_contexto_no_crea_galpon_bajo_granja_de_a` (`400 BR-07`) | La pertenencia se resuelve por la granja; sin empresa **falla cerrado** | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Operación con galpón ajeno | `test_tenancy_masters_certification_04.py::test_cert04_operacion_con_galpon_de_otra_empresa_da_br07` | `BR-07` («la ubicación: el galpón del evento es de la empresa de su granja»); el evento **no** se archiva | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |
| Control positivo | `test_uat_…_houses_tenancy.py::test_control_positivo_el_actor_opera_sus_propios_galpones` | Lo propio sí se opera | `LOCAL_SUITE_PASS` | `PUBLIC_RUNTIME_NOT_EXERCISED` |

### 3.5 Resumen de la matriz

```text
TIPOS_CUBIERTOS = incubator_plants (hatcheries) · incubator_machines (incubators) · hatcher_machines (hatchers) · poultry_houses (houses)
SUPERFICIES_CUBIERTAS = listado · búsqueda · paginación · detalle (+edición/baja) · selección (anidada por padre) · alta bajo padre ajeno · creación de operaciones por ID de otra empresa
CLASIFICACION = LOCAL_SUITE_PASS en todas las celdas locales · PUBLIC_RUNTIME_NOT_EXERCISED en todas las celdas de runtime público
HUECOS_DE_COBERTURA_CONOCIDOS = 2 (paginación explícita de hatcheries; ruta anidada /masters/hatcheries/{id}/hatchers sin prueba propia de SuperAdmin — ya registrado en CERTIFICACION_AISLAMIENTO_MAESTROS.md §5)
```
---

## 4. Documentos de política y certificación de aislamiento

| Documento | Qué aporta |
|---|---|
| `audit/ga-breeder-hatchery-owner-decisions-uat-recovery-04/CERTIFICACION_AISLAMIENTO_MAESTROS.md` | Certificación **local** de `incubators`, `hatchers` y `houses` (22-12-2026): `TENANT_A → OWN_MASTERS = PASS`, `TENANT_B → OWN_MASTERS = PASS`, `TENANT_A → TENANT_B_MASTER = DENY (PASS)`; tabla requisito→prueba (`test_cert04_…`, 30 casos); mutaciones 8/8 KILLED; hallazgos SEC-04-01…05. Declara su límite: «Es una certificación local; la verificación en UAT… queda **bloqueada**». |
| `audit/remediation/TENANT_RESOURCE_CLASSIFICATION.md` | Clasificación GLOBAL / INQUILINO de los recursos; su contradicción sobre `breeds` quedó resuelta a favor de **GLOBAL** con DEC-14 modelo A (`TASK_CLOSURE_REPORT.md`, «Observaciones»). |
| `audit/ga-owner-domain-decisions-sec04-uat-enablement-05/DEC14_RAZAS_Y_CATALOGOS_GLOBALES.md` | Política de DEC-14, explotación demostrada, contención C-1/C-2/C-3, seguimiento de frontend y la **consulta de solo lectura a la base real (§7)** pendiente del administrador. |
| `audit/ga-uat-breeder-production-s1-hatchery-s2/MASTER_FINDINGS.md` | Origen del hallazgo **HAT-S2-05**: «la lista de máquinas muestra todas las del maestro, sin filtrar por la planta elegida; además `/masters/incubators|hatchers|houses` devolvía máquinas de otras empresas» (severidad ALTA por fuga entre empresas). |

---

## 5. DEC-14 (razas y fases productivas)

**Política ratificada el 25-12-2026 = MODELO A:** las razas (`breeds`) y las fases productivas (`productive_phases`) son
**catálogos de plataforma, de solo lectura para las empresas**, administrados **únicamente por la autoridad global**. Las fases
productivas son de plataforma en cualquier caso. El modelo A es **exactamente** lo ya implementado: **sin código ni migración
nuevos** en la fase D (cabeza Alembic `k6f7a8b9c0d1`, rutas 244, tablas 65).

| Pieza | Commit | Qué hace | ¿Ancestro de `029fcee`? |
|---|---|---|---|
| Contención **C-1** | `c5685c7` | `backend/app/masters/service.py`: `_CATALOGOS_SOLO_AUTORIDAD_GLOBAL = {breeds, productive_phases}` y `_exigir_autoridad_global()` → **`403`** en alta, edición y baja para quien no es autoridad global, **antes** de resolver la fila; la lectura no cambia | `YES` |
| Contención **C-2** | `c5685c7` | `_verificar_linea_genetica`: la línea genética de una raza debe ser visible para el actor (`verificar_catalogo_de_empresa`, detalle neutro `BR-07`) | `YES` |
| Contención **C-3** | `ab05da2` | `backend/app/lots/service.py`: la raza del lote debe existir y estar vigente → `400 BR-07` «Raza no encontrado» / «Raza inactiva» | `YES` |
| Seguimiento en **frontend** | `9215a09` | `frontend/src/pages/masters/MasterListPage.tsx`: `breeds` y `productive-phases` de solo lectura para quien no es SuperAdmin, sin Nuevo/Editar/Desactivar/Reactivar, con aviso i18n es/en | `YES` |
Suites que lo certifican localmente (leídas hoy):

- `backend/tests/test_sec04_01_shared_catalogs_05.py` — **23 casos, todos en verde y sin `xfail`**. Antes de la contención, 6 casos
  de explotación (`xfail` estricto) fallaban: renombrar / dar de baja / crear una raza compartida desde un rol de empresa,
  editar / dar de baja una fase productiva, y crear una raza colgada de la línea genética de otra empresa. Hoy los seis **pasan**
  con el `xfail` retirado (`403` / rechazo). Los 6 casos de control (rol de solo lectura → `403`; ambas empresas ven la raza
  global; líneas genéticas ajenas → `404`; catálogos de empresa ajenos → `404`; el alta ignora un `company_id` ajeno) siguen en
  verde.
- `backend/tests/test_sec04_01_c3_lot_breed_05.py` — **8 casos** (C-3): raza inexistente y raza inactiva rechazadas al crear el
  lote y al cambiar la raza; semántica `OD-21` (reenviar el mismo id, omitirlo o ponerlo a `null` no valida).
- `backend/tests/test_tenancy_catalog_matrix_05.py` — **matriz de 14 catálogos de empresa, 86 casos**: listado, búsqueda,
  detalle, edición, baja, alta con `company_id` ajeno, y los dos catálogos con filas de plataforma
  (`mortality-causes`, `cull-causes`).
- Frontend: `frontend/src/pages/masters/__tests__/sec0401.globalCatalogsReadOnly.test.tsx` — **4 casos** (RED 2 → GREEN 4).

Verificación de cierre **previa** (no re-ejecutada como regresión completa en esta tarea):

```text
S30 = 117 passed   (test_sec04_01_shared_catalogs_05.py + test_sec04_01_c3_lot_breed_05.py + test_tenancy_catalog_matrix_05.py)
EVIDENCIA = audit/ga-owner-domain-decisions-sec04-uat-enablement-05/S30-dec14-modeloA-verificacion.log
HEAD_VERIFICADO = 5cb6015be20f7bb1cd4dc93f105165639f146329   (código idéntico al de 029fcee; git diff 5cb6015 029fcee -- backend/ frontend/ e2e/ vacío)
CLASIFICACION = LOCAL_SUITE_PASS · PUBLIC_RUNTIME_NOT_EXERCISED
SEC04_01 = CLOSED (modelo A)
```

**Reserva no bloqueante que sigue abierta — consulta de solo lectura a la base real (§7 de `DEC14_RAZAS_Y_CATALOGOS_GLOBALES.md`).**
Requiere una cuenta de lectura en la base real, la facilita el administrador y devuelve solo recuentos: (1) cuántas razas existen
y de qué línea/empresa; (2) qué razas y fases se crearon o editaron desde una cuenta de empresa (auditoría, módulo «masters»,
entidades `breed` y `productivephase`); (3) qué roles de empresa tienen `masters` con crear / editar / dar de baja. **No se tiene
acceso a la base real desde este equipo** y no se intentó obtener.

```text
DEC14_REAL_DB_READONLY_VERIFICATION = PENDING_ADMINISTRATOR
```

Limitaciones registradas y **sin cambios**: `OD-14.d` (la autoridad global sin empresa seleccionada puede crear razas y fases pero
un `PUT`/`DELETE` le responde `404` por el filtro *fail-closed*; ampliar `_CONTROL_GLOBAL` toca una superficie certificada de
OD-14); el **modelo C** queda como alternativa **NO implementada**; el **modelo B**, desaconsejado.
---

## 6. Regresión dirigida de esta tarea

Se ejecutó una **regresión dirigida de backend** (308 casos recogidos: históricas de incubadora v4, `test_uat_s2_*`,
aislamiento de maestros y galpones, pesos y las suites de DEC-14) con el arnés completo del repositorio: PostgreSQL de pruebas en
espacio de usuario, base reseteada, cadena real de migraciones aplicada hasta `k6f7a8b9c0d1`, `tablas=65`, head en BD = head en
código, seeds aplicados. Se ejecutó también la **regresión dirigida de frontend** de las suites del panel de unidades de negocio.

```text
LOG = audit/ga-correct-url-runtime-certification-06/S31-regresion-dirigida-backend.log
RESULTADO = 308 passed, 3 warnings in 154.77s · RC=0
HEAD_VERIFICADO = 029fceedd2cf85fd0a39d3673cc920c530c49d5c
SUITES = test_cutover_hatchery_v4_br03_unknown.py · test_cutover_hatchery_v4_o15.py · test_cutover_hatchery_v4_od02.py · test_cutover_hatchery_v4.py · test_uat_s2_o23_null_to_master.py · test_uat_s2_operations_pins.py · test_uat_s2_owner_decisions_a.py · test_uat_s2_owner_decisions_b.py · test_uat_s2_owner_decisions_c.py · test_uat_s2_owner_decisions_cat.py · test_uat_breeder_hatchery_s2_houses_tenancy.py · test_uat_breeder_hatchery_s2_masters_tenancy.py · test_uat_breeder_hatchery_s2_weights.py · test_sec04_01_shared_catalogs_05.py · test_sec04_01_c3_lot_breed_05.py · test_tenancy_catalog_matrix_05.py   (todas bajo backend/tests/)
LOG_FRONTEND = audit/ga-correct-url-runtime-certification-06/S32-regresion-dirigida-frontend.log
RESULTADO_FRONTEND = 2 files passed, 10 tests passed   (vitest 4.1.11, 1.85s)
SUITES_FRONTEND = frontend/src/pages/users/__tests__/gaFe02.userBuPanel.test.tsx · frontend/src/pages/users/__tests__/uatAdminRbac.userBuPanel.test.tsx
CLASIFICACION = LOCAL_SUITE_PASS (evidencia de CÓDIGO, no de runtime público)
```

> **Alcance de esta evidencia (honradez).** Esta regresión dirigida se ejecutó en la **máquina del equipo técnico**, con la
> **base de pruebas aislada del arnés** (PostgreSQL en espacio de usuario, base reseteada y migrada desde cero), **no contra el
> ambiente público** `https://avicola.soluciones-innova.net`. Es, por tanto, **evidencia de código** —sobre el mismo código que
> corre en UAT (`029fcee`, `git diff 5cb6015 029fcee -- backend/ frontend/ e2e/` vacío)— y **no** evidencia de runtime público:
> ningún endpoint ni pantalla con sesión se ejercitó en el ambiente público.

**Los resultados de regresión completos que se citan en este documento son de referencia previa y NO se re-ejecutaron aquí como
regresión completa:**

```text
REGRESION_COMPLETA_BACKEND_PREVIA  = 2508 passed, 60 skipped   (S25-regresion-completa-c-dec02.log, 39m21s; S27-regresion-postmutacion-c-dec02-backend.log, 38m18s)
REGRESION_COMPLETA_FRONTEND_PREVIA = 146 archivos · 972 passed + 1 skipped   (S26-frontend-completo-c-dec02.log; S28-frontend-postmutacion-c-dec02.log; tsc -b rc=0 y vite build OK)
EVIDENCIAS = audit/ga-owner-domain-decisions-sec04-uat-enablement-05/S25…S30
HEAD_DE_ESAS_MEDICIONES = 5cb6015 (código idéntico al de 029fcee: el código no cambió entre 5cb6015 y 029fcee)
```

> Nota: los logs `S25`–`S28` no imprimen su propio SHA; el SHA consta en `TASK_CLOSURE_REPORT.md` y en `S30`, que sí lo declara
> (`HEAD=5cb6015be20f7bb1cd4dc93f105165639f146329`). El árbol de producto de `5cb6015` y el de `029fcee` son iguales
> (`git diff --name-only 5cb6015 029fcee` = 6 archivos, todos bajo `audit/ga-owner-domain-decisions-sec04-uat-enablement-05/`).
---

## 7. Regresiones históricas

Cada fila: la prueba que la conserva, qué fija y su estado. El estado `PRESERVED_BY_FULL_REGRESSION` significa que la
regresión **completa** previa (backend 2508 passed / 60 skipped · frontend 972 passed + 1 skipped, sobre código **sin cambios**
desde `7158d26` en adelante) la incluye y está en verde; para las de backend, además, se re-ejecutaron en la regresión dirigida
de esta tarea (`S31`, `308 passed, RC=0`), y para la de frontend en la regresión dirigida de frontend (`S32`, `10 tests passed`).

| # | Regresión | Prueba(s) | Qué fija (leído en el archivo) | Estado |
|---|---|---|---|---|
| 1 | `HATCHERY_V4_PRELOAD` | `backend/tests/test_cutover_hatchery_v4.py` (SPEC 018, AC-V4-01..12) y `backend/tests/test_cutover_hatchery_v4_od02.py` (OD-HATCH-V4-02 RATIFIED, casos PIT-PRELOAD-01..06, PIT-POST-01..03) | La **fosa es un movimiento PRE-CARGA**: se descuenta de los huevos **recibidos** y, cuando se cargan, ya se descontó; `eggs_set + no incubables + fosa ≤ eggs_received` (D-21), sin `pit ≤ set` (D-22), `eggs_in_process = set − transferred` (D-23) y **sin doble descuento** | `PRESERVED_BY_FULL_REGRESSION (2508 backend / 972 frontend, código sin cambios desde 7158d26)` · `TARGETED_RERUN = PASS (S31)` |
| 2 | `BR03_UNKNOWN_SAFETY` | `backend/tests/test_cutover_hatchery_v4_br03_unknown.py` (SPEC 018 §10, BR03-U01..U07) | **`UNKNOWN ≠ 0`**: con un componente pre-carga UNKNOWN la suma conocida es una **cota superior**, no un saldo; BR-03 deniega toda carga positiva (`CUTOVER_BALANCE_INCOMPLETE`) hasta que la corrección gobernada complete el dato | `PRESERVED_BY_FULL_REGRESSION (…)` · `TARGETED_RERUN = PASS (S31)` |
| 3 | `O15_UNKNOWN_AGGREGATION` | `backend/tests/test_cutover_hatchery_v4_o15.py` (SPEC 018 §8, AC-O15-01..07) | El **agregado** del preview no convierte UNKNOWN en 0: D-18 total UNKNOWN (`null`) si alguna fila es UNKNOWN (`[900, UNKNOWN, 0] → UNKNOWN`, `[0,0] → 0`, `[] → 0`); D-19 publica `<clave>_status` y `<clave>_unknown_rows`; NOT_APPLICABLE aporta 0 y no propaga | `PRESERVED_BY_FULL_REGRESSION (…)` · `TARGETED_RERUN = PASS (S31)` |
| 4 | `O23_NULL_TO_MASTER` | `backend/tests/test_uat_s2_o23_null_to_master.py` (`spec 020 §7`, O23-B01..B09) | De `NULL` al maestro: el campo vacío aparece en el selector de corrección con su catálogo y sin nombre, la corrección que lo completa deja el antes nulo y el después con nombre, un maestro desactivado o ajeno no se acepta y un campo que el tipo de evento no admite tampoco; simetría al vaciar | `PRESERVED_BY_FULL_REGRESSION (…)` · `TARGETED_RERUN = PASS (S31)` |
| 5 | `BREEDER_CRIA_SESSION2` | `backend/tests/test_uat_s2_*` (`corrections_masters`, `corrections_messages`, `operations_pins`, `owner_decisions_a/b/c/cat`, `review_filters`, `write_contract`, `o23_null_to_master`) y `backend/tests/test_uat_breeder_hatchery_s2_*` (`masters_tenancy`, `houses_tenancy`, `weights`, `validation_handler`) | Reglas y contratos de la Sesión 2 de Reproductoras–Cría y de los maestros/pesos de la Sesión 2 de Incubadora (aislamiento de máquinas y galpones, peso no negativo, manejador de validación) | `PRESERVED_BY_FULL_REGRESSION (…)` · `TARGETED_RERUN = PASS (S31)` |
| 6 | `USER_BUSINESS_UNIT_PANEL` | `frontend/src/pages/users/__tests__/gaFe02.userBuPanel.test.tsx` (8 casos) y `frontend/src/pages/users/__tests__/uatAdminRbac.userBuPanel.test.tsx` (5 casos) | Panel «Unidades de negocio» del usuario: separación dura entre estado de la EMPRESA y estado del USUARIO (AC-UBU-04), endpoints exactos de concesión/revocación, «Revocar» en `ConfirmDialog` por encima del `Modal`, concesión viva si existe o la revocada más reciente | `PRESERVED_BY_FULL_REGRESSION (…) ` (frontend; cierre O-28 en los commits `906e198` y `28fa481`) · `TARGETED_RERUN = PASS (S32)` |
Verificación de los SHA citados con `git log --oneline | grep` (leído hoy, solo lectura):

```text
5ac2af3  fix(operaciones): … el formulario impide el peso promedio negativo (RP-S1-05B)
396c998  fix(operaciones): … el peso promedio solo admite valores finitos >= 0 (RP-S1-05B)
6c1ff5b  fix(maestros): … maquinas y galpones acotados por empresa
1c60d5c  fix(incubadora): … el selector de maquina se acota a la planta elegida … (HAT-S2-05)
c5685c7  fix(seguridad): SEC-04-01 contención C-1 y C-2
9215a09  fix(frontend): SEC-04-01 razas y fases productivas se leen de solo lectura para quien no es autoridad global
ab05da2  fix(lotes): SEC-04-01 C-3 la raza del lote debe existir y estar vigente …
e2b15db  feat(operaciones): DEC-12 … y DEC-09 … (RR-35/RR-36)
d2c4a3c  feat(operaciones): DEC-04 … (RR-37)
1aa2236  feat(lotes): DEC-08/DEC-13 … (RR-38, RR-39)
ad92aca  feat(operaciones): DEC-11/DEC-10 … (RR-40, RR-41)
eda0d01  feat(operaciones): DEC-06 fase 1 … (RR-42)
7158d26  feat(correcciones): DEC-02 fase 1 … (RR-43, BR-02)
906e198  test(users): SPEC 013 §8 O-28 - el panel de unidades se consulta cuando termina la carga
28fa481  docs(users): SPEC 013 §8 O-28 - certificación local del panel de unidades
5cb6015  test(correcciones): DEC-02 fase 1 cierre … regresión completa backend 2508 passed y frontend 972 passed
029fcee  docs(catalogos): DEC-14 modelo A ratificado (25-12-2026) … verificacion 117 passed; SEC04_01 CLOSED (modelo A); fase D completada
```

La evidencia del cierre O-28 que vive fuera del repositorio (en el directorio de memoria del equipo) **no se cita**: se usan los
commits `906e198` y `28fa481`, que están en `git log`.

---

## 8. Variables finales de esta verificación

```text
CROSS_TENANT_MASTER_ACCESS = DENY (LOCAL_SUITE_PASS; no ejercitado en runtime público)
CROSS_TENANT_OPERATION_CREATION = DENY (LOCAL_SUITE_PASS; no ejercitado en runtime público)
DEC14 = MODELO_A_CLOSED_LOCAL; REAL_DB_PENDING
DEC14_REAL_DB_READONLY_VERIFICATION = PENDING_ADMINISTRATOR
BACKEND_REJECTS_FOREIGN_IDS = YES (BR-07 «<recurso> no encontrado», backend/app/tenancy.py)
VISUAL_FILTER_IS_NOT_THE_ONLY_DEFENSE = YES
PUBLIC_API_REQUIRES_AUTH = YES (401 en /api/v1/operations y /api/v1/masters/breeds)
API_DOCS_PUBLICA = NO (/openapi.json y /docs devuelven la SPA)
SESSION_EXERCISED = NO (sin cuentas de prueba; no se restablecieron claves)
PASSWORDS_RESET = NO
S31_TARGETED_RERUN = PASS (308 passed, 3 warnings in 154.77s · RC=0 · sobre HEAD 029fceedd2cf85fd0a39d3673cc920c530c49d5c; ver S31-regresion-dirigida-backend.log)
S32_TARGETED_RERUN = PASS (2 files passed, 10 tests passed; ver S32-regresion-dirigida-frontend.log)
TARGETED_RERUN_IS_PUBLIC_RUNTIME_EVIDENCE = NO (máquina del equipo técnico con la base de pruebas aislada del arnés; no contra el ambiente público)
FULL_REGRESSION_PREVIA = 2508 backend passed / 60 skipped · 972 frontend passed + 1 skipped (código sin cambios desde 7158d26)
PRODUCTION_TOUCHED = NO (avicola.liderpollo.online, main 81ef5c7)
```
---

## 9. Límites declarados (honestidad de la evidencia)

1. **Nada de lo certificado aquí se ejercitó en el ambiente público.** Todas las comprobaciones de aislamiento y de DEC-14 son
   `LOCAL_SUITE_PASS`: la suite certificada del repositorio, sobre el mismo código que corre en UAT (SHA idéntico y `git diff`
   vacío entre `5cb6015` y `029fcee`). No hay `PUBLIC_RUNTIME_PASS` de aislamiento porque **no hay sesión**.
2. **No se restablecieron contraseñas `qa.*`** ni se intentó obtener acceso a la base de pruebas: no hay SSH ni credenciales, y
   no se buscaron.
3. **La consulta a la base real de DEC-14 (§7) sigue pendiente del administrador.**
4. **Dos huecos de cobertura** documentados en la matriz (§3.1 y §3.3), sin ampliarlos en esta tarea documental.
5. **La regresión dirigida de esta tarea se ejecutó en la máquina del equipo técnico**, con la base de pruebas aislada del
   arnés, **no contra el ambiente público**: `S31` (backend) = `308 passed, 3 warnings in 154.77s`, `RC=0`, sobre `HEAD`
   `029fceedd2cf85fd0a39d3673cc920c530c49d5c`; `S32` (frontend) = `2 files passed, 10 tests passed`. Es **evidencia de código**,
   no de runtime público.
6. **Producción no se tocó** (`avicola.liderpollo.online`, main `81ef5c7`): no tiene estas correcciones y no sirve para la
   revisión de la propietaria.

