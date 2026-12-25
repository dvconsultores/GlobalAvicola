# A2 · Prueba de sensibilidad (mutaciones) de DEC-11 / DEC-10

```text
FASE = A2 (DEC-11 → DEC-10: el despacho de huevos declara su destino y el transporte es obligatorio hacia una planta incubadora)
IMPL_SHA = ad92aca  (ad92aca4561720ed68af67e98fea965b3d7059ea · rama develop)
RULES = RR-40 «Indique el destino del despacho de huevos» · RR-41 «El transporte es obligatorio cuando los huevos se despachan a una planta incubadora»
SUITE_BACKEND = backend/tests/test_a2_dec11_dec10_egg_dispatch.py (18 casos)
SUITE_FRONTEND = frontend/src/pages/operations/__tests__/a2.dec11.dec10.eggDispatch.test.tsx (15 casos)
MUTACIONES_EJECUTADAS = 16 (backend M1..M8 · frontend F1..F8)
RESULTADO = 16 de 16 MUERTAS · 0 SUPERVIVIENTES
NO_MUTADA = M9 (tenencia de la granja destino): no es código nuevo de A2 — la cubre verificar_ubicacion (backend/app/tenancy.py) y sus pruebas existentes
```

Método: cada mutación se aplicó sobre el árbol de trabajo partiendo de `IMPL_SHA` y se **restauró** con
`git restore --source=ad92aca4561720ed68af67e98fea965b3d7059ea -- <archivo>` antes de la siguiente. Una mutación
se declara **MUERTA** cuando la suite dirigida pasa de verde a rojo; la prueba que la mata se nombra en la última
columna. **Estado verificado al redactar este documento:** `git diff -- backend frontend` vacío — ninguna mutación
quedó aplicada.

## Backend — `backend/tests/test_a2_dec11_dec10_egg_dispatch.py`

Archivos mutados: `backend/app/operations/service.py` y `backend/app/operations/validators.py` y
`backend/app/operations/enrichment.py`.

| # | Archivo | Mutación | Resultado | Prueba que la mata |
|---|---|---|---|---|
| M1 | `service.py` | Quitar la verificación de **propiedad y actividad de la planta destino** en el alta de `egg_dispatch` (se elimina la llamada a `verificar_catalogo_de_empresa(self.db, Hatchery, data.destination_hatchery_id, self.company_id, "Planta", exigir_activo=True)`): la planta de otra empresa o inactiva se acepta. | **MUERTA** | `test_dec11_02_planta_de_otra_empresa_es_br07_y_no_persiste_nada` |
| M2 | `service.py` | Quitar la guarda «**La incubadora no pertenece a la planta seleccionada**» (`BR-07` cuando `_planta_de_la_maquina(incubator_id) != destination_hatchery_id`): el formato transitorio puede declarar una planta distinta de la de su máquina. | **MUERTA** | `test_dec11_05_incubadora_de_otra_planta_que_la_declarada_es_br07` |
| M3 | `validators.py` | `RR-41` **deja de exigirse cuando hay planta**: en `exigir_destino_y_transporte_del_despacho` la condición `(destination_hatchery_id is not None or incubator_id is not None) and transport_id is None` nunca se cumple; despachar a planta sin transporte se acepta. | **MUERTA** | `test_dec10_03_planta_sin_transporte_es_rr41_y_no_persiste_nada` |
| M4 | `validators.py` | **Eliminar `RR-40`**: se quita el `raise BusinessRuleViolation(MENSAJE_DESPACHO_SIN_DESTINO, "RR-40")`; un despacho sin ningún destino (ni planta, ni máquina, ni granja) se persiste. | **MUERTA** | `test_dec10_01_sin_ningun_destino_es_rr40_y_no_persiste_nada` |
| M5 | `service.py` | **No derivar la planta de la máquina legacy** (`planta_de_la_maquina` siempre `None` / no se consulta `_planta_de_la_maquina`): el formato transitorio que trae `hatchery_params[0].incubator_id` deja de guardar su planta en `operational_events.destination_hatchery_id`. | **MUERTA** | `test_dec11_04_formato_transitorio_deriva_la_planta_de_la_incubadora` |
| M6 | `service.py` | **`RR-40`/`RR-41` después de `BR-02`**: se mueve la llamada a `exigir_destino_y_transporte_del_despacho(...)` detrás de `validate_egg_dispatch(...)`, de modo que un despacho sin destino y con cantidad excesiva responde `BR-02` en lugar de `RR-40`. | **MUERTA** | `test_dec10_05b_sin_destino_y_cantidad_excesiva_es_rr40_y_no_br02` |
| M7 | `service.py` | **`PUT` retroactivo**: la edición reevalúa `RR-40`/`RR-41` (la compuerta de no retroactividad desaparece), de modo que editar un despacho histórico sin destino ni transporte se rechaza. | **MUERTA** | `test_dec10_06_el_put_no_reevalua_el_destino_y_deniega_la_planta_ajena` |
| M8 | `enrichment.py` | `ev.planta_destino_nombre` **siempre `None`** (se sustituye `plantas.get(ev.planta_destino)` por `None`): la lectura pierde el nombre de la planta incubadora destino del despacho. | **MUERTA** | `test_dec11_01_planta_propia_activa_con_transporte_se_guarda_y_se_lee` |
| M9 | — (**no se muta**) | **Tenencia de la granja destino.** No es código nuevo de A2: ya la cubre `verificar_ubicacion` (`backend/app/tenancy.py`) y sus pruebas existentes, que se ejecutan en la regresión completa. | — | — |

## Frontend — `frontend/src/pages/operations/__tests__/a2.dec11.dec10.eggDispatch.test.tsx`

Archivos mutados: `frontend/src/pages/operations/operationPayload.ts`, `frontend/src/pages/operations/OperationFormPage.tsx` y
`frontend/src/pages/operations/OperationDetailPage.tsx`.

| # | Archivo | Mutación | Resultado | Pruebas que la matan |
|---|---|---|---|---|
| F1 | `operationPayload.ts` | `errorDeDestinoDeDespacho` **sin exigir destino**: se elimina el `return 'operations.dispatchDestinationRequired'`; un despacho sin planta, sin granja y sin máquina pasa la compuerta del cliente. | **MUERTA** | `DEC10-01`, `DEC10-07`, `DEC10-08` |
| F2 | `operationPayload.ts` | **Sin transporte obligatorio con planta**: se elimina el `return 'operations.dispatchTransportRequired'`; despachar a planta sin transporte pasa la compuerta del cliente. | **MUERTA** | `DEC10-02`, `DEC10-05`, `DEC10-07`, `DEC10-09` |
| F3 | `OperationFormPage.tsx` | **Reinyectar `incubator_id`** en el envío del despacho (se deja de retirar `hatchery_params.0.incubator_id` del payload): el formato anterior vuelve a viajar desde el formulario. | **MUERTA** | `DEC11-02` |
| F4 | `OperationFormPage.tsx` | **No limpiar el otro destino al cambiar de tipo**: el `onChange` del selector «Tipo de destino» deja de borrar `destination_hatchery_id` / `destination_farm_id`, de modo que el envío declara dos destinos. | **MUERTA** | `DEC11-03` |
| F5 | `OperationFormPage.tsx` | **Tipo por defecto granja**: el estado inicial del selector pasa de `'hatchery'` a `'farm'`; el formulario abre en «Otro destino (granja)» y no en «Planta incubadora». | **MUERTA** | `DEC11-01`, `DEC11-02`, `DEC11-03`, `DEC10-09` |
| F6 | `OperationFormPage.tsx` | **Transporte obligatorio también con granja**: la exigencia de transporte y su marca de obligatorio se aplican a todo destino (`despachoAPlanta` deja de condicionarlas); «Otro destino (granja)» pasa a exigir transporte. | **MUERTA** | `DEC10-04`, `DEC10-10`, `DEC11-03` |
| F7 | `OperationDetailPage.tsx` | **Sin fila de planta en el detalle**: se deja de dibujar la fila «Planta incubadora destino» con `planta_destino_nombre`; el detalle no nombra la planta destino. | **MUERTA** | `DEC11-04` |
| F8 | `OperationFormPage.tsx` | **Sin asterisco de Transporte**: se quita el `<span> *</span>` de la etiqueta «Transporte», que deja de marcar la obligatoriedad cuando el destino es una planta incubadora. | **MUERTA** | `DEC10-09` |

## Totales

```text
BACKEND  = 8 mutaciones (M1..M8) · 8 MUERTAS · 0 SUPERVIVIENTES   (M9 no se muta: no es código nuevo)
FRONTEND = 8 mutaciones (F1..F8) · 8 MUERTAS · 0 SUPERVIVIENTES
TOTAL    = 16 de 16 MUERTAS · 0 SUPERVIVIENTES

Estado tras restaurar: git diff vacío (backend y frontend en IMPL_SHA = ad92aca).
Ninguna mutación quedó aplicada y ninguna prueba se relajó para obtener verde.
```

La regresión completa y los E2E posteriores a las mutaciones están en `S19-regresion-postmutacion-a2-backend.log`,
`S20-frontend-postmutacion-a2.log` y `S21-e2e-postmutacion-a2.log`, y sus cifras en la sección «Fase A2 — DEC-11 / DEC-10»
de `TASK_CLOSURE_REPORT.md`.
