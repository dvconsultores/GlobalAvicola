# B2 · Prueba de sensibilidad (mutaciones) de DEC-06 fase 1

```text
FASE = B2 (DEC-06 fase 1: el despacho de pollitos declara su granja destino propia)
IMPL_SHA = eda0d01  (eda0d01cb09719fb4252d7a9d73fc96ac3ef18fe · rama develop · aún sin push al escribir esto)
RULES = RR-42 «Indique la granja destino del despacho de pollitos»
SUITE_BACKEND = backend/tests/test_b2_dec06_chick_dispatch_destination.py (11 casos: dec06_01..10 + dec06_07b)
SUITE_FRONTEND = frontend/src/pages/operations/__tests__/b2.dec06.chickDispatchDestination.test.tsx (8 casos)
MUTACIONES_EJECUTADAS = 13 (backend M1..M7 · frontend F1..F6)
RESULTADO = 13 de 13 MUERTAS · 0 SUPERVIVIENTES  (M4 sobrevivió en la primera pasada y murió con dec06_07b)
SIN MIGRACIÓN = cabeza Alembic k6f7a8b9c0d1 · rutas 244 · tablas 65
```

Método: cada mutación se aplicó sobre el árbol de trabajo partiendo de `IMPL_SHA` y se **restauró** con
`git restore --source=eda0d01cb09719fb4252d7a9d73fc96ac3ef18fe -- <archivo>` antes de la siguiente. Una mutación
se declara **MUERTA** cuando la suite dirigida pasa de verde a rojo; la prueba que la mata se nombra en la última
columna. **Estado verificado al redactar este documento:** `git diff -- backend frontend` solo muestra
`backend/tests/test_b2_dec06_chick_dispatch_destination.py` (el caso `dec06_07b`, añadido tras la mutación `M4` y
aún sin commitear) — ninguna mutación quedó aplicada.

## Backend — `backend/tests/test_b2_dec06_chick_dispatch_destination.py`

Archivos mutados: `backend/app/operations/service.py`, `backend/app/operations/validators.py` y
`backend/app/tenancy.py`.

| # | Archivo | Mutación | Resultado | Prueba que la mata |
|---|---|---|---|---|
| M1 | `service.py` | **Quitar `RR-42` del alta**: se elimina la llamada `exigir_destino_del_despacho_de_pollitos(data.destination_farm_id)` de la rama `CHICK_DISPATCH` del alta; un despacho de pollitos sin granja destino se persiste. | **MUERTA** | `test_dec06_02_sin_granja_destino_es_rr42_y_no_persiste_nada` |
| M2 | `service.py` | **`RR-42` después del saldo (`BR-04`)**: la llamada se mueve detrás de `validate_chick_dispatch(...)`, de modo que un despacho de pollitos sin destino y con cantidad excesiva responde `BR-04` en lugar de `RR-42`. | **MUERTA** | `test_dec06_05_sin_destino_y_cantidad_excesiva_es_rr42_y_no_br04` |
| M3 | `service.py` | **Quitar `RR-42` del `PUT`**: se elimina la guarda de la edición (`tipo == CHICK_DISPATCH and "destination_farm_id" in cambios and event.destination_farm_id is not None`); la edición se convierte en la puerta de atrás y un `PUT` que retira la granja destino ya declarada se acepta. | **MUERTA** | `test_dec06_08_el_put_que_borra_la_granja_destino_es_rr42` |
| M4 | `service.py` | **`PUT` retroactivo**: la edición reevalúa `RR-42` sobre la granja que el **cuerpo reenvía** (se llama a `exigir_destino_del_despacho_de_pollitos(cambios["destination_farm_id"])` con solo exigir que el cuerpo traiga la clave, sin mirar si el despacho ya declaraba una); editar un despacho histórico sin destino reenviando la granja vacía se rechaza. **En su forma literal SOBREVIVIÓ** (`dec06_07` no manda la clave `destination_farm_id`, así que la mutación no la alcanzaba); se añadió `test_dec06_07b` —el `PUT` con `destination_farm_id: null` **explícito** sobre un histórico sin destino— y la mutación **murió**. | **MUERTA** | `test_dec06_07b_el_put_con_destino_nulo_explicito_sobre_un_historico_sin_destino_es_posible` |
| M5 | `validators.py` | **La función pura nunca rechaza**: en `exigir_destino_del_despacho_de_pollitos` la condición `if destination_farm_id is None` pasa a `if False` (o la función retorna antes de comprobar); el despacho de pollitos sin granja destino pasa el validador. | **MUERTA** | `test_dec06_02_sin_granja_destino_es_rr42_y_no_persiste_nada` |
| M6 | `service.py` | **`RR-42` aplicada también al `egg_dispatch`**: la llamada se añade a la rama del despacho de huevos; el despacho de huevos (que se rige por `RR-40`/`RR-41`) empieza a exigir granja destino. | **MUERTA** | `test_dec06_10_el_despacho_de_huevos_no_exige_granja_destino` |
| M7 | `tenancy.py` | **Omitir la verificación de tenencia de la granja destino** en `verificar_ubicacion`: la granja destino de **otra empresa** deja de responderse con `BR-07` «Granja destino no encontrado» y el despacho se persiste contra una granja ajena. Es código preexistente, no nuevo de B2; se mutó para demostrar que `RR-42` no lo sustituye. | **MUERTA** | `test_dec06_03_granja_destino_de_otra_empresa_es_br07_y_no_persiste_nada` |

## Frontend — `frontend/src/pages/operations/__tests__/b2.dec06.chickDispatchDestination.test.tsx`

Archivos mutados: `frontend/src/pages/operations/operationPayload.ts`,
`frontend/src/pages/operations/OperationFormPage.tsx` y `frontend/public/locales/es/translation.json`.

| # | Archivo | Mutación | Resultado | Pruebas que la matan |
|---|---|---|---|---|
| F1 | `operationPayload.ts` | `errorDeDestinoDeDespachoDePollitos` **siempre `null`**: se antepone un `return null` al filtro de tipo; el despacho de pollitos sin granja destino pasa la compuerta del cliente. | **MUERTA** | `DEC06-01`, `DEC06-04`, `DEC06-06` |
| F2 | `OperationFormPage.tsx` | **Sin uso en el envío**: se quita la compuerta `faltaDeGranjaDestino = errorDeDestinoDeDespachoDePollitos(...)` (su bloque `if (faltaDeGranjaDestino) { setUbicacionError(...); ... return }` se sustituye por `void errorDeDestinoDeDespachoDePollitos`); el formulario envía el despacho sin granja destino. | **MUERTA** | `DEC06-06` |
| F3 | `operationPayload.ts` | **La regla se aplica a cualquier tipo**: se elimina `if (eventType !== 'chick_dispatch') return null`; cualquier evento sin `destination_farm_id` pasa a exigir granja destino. | **MUERTA** | `DEC06-03` |
| F4 | `OperationFormPage.tsx` | **Sin asterisco de obligatorio**: se quita el `<span aria-hidden="true" className="text-red-500"> *</span>` de la etiqueta «Granja destino»; el campo deja de marcar la obligatoriedad. | **MUERTA** | `DEC06-05` |
| F5 | `operationPayload.ts` | **Id nulo en vez de `idDeclarado`**: la comprobación `!idDeclarado(valores?.destination_farm_id)` pasa a `valores?.destination_farm_id == null`, de modo que el id `0`, `'0'` o `NaN` cuentan como granja destino declarada. | **MUERTA** | `DEC06-04` |
| F6 | `frontend/public/locales/es/translation.json` | **Texto español distinto del ratificado**: la clave `operations.chickDispatchDestinationRequired` se sustituye por otro texto (el del despacho de huevos); el asistente deja de mostrar el mensaje ratificado de `RR-42`. | **MUERTA** | `DEC06-04b`, `DEC06-06` |

## Totales

```text
BACKEND  = 7 mutaciones (M1..M7) · 7 MUERTAS · 0 SUPERVIVIENTES
FRONTEND = 6 mutaciones (F1..F6) · 6 MUERTAS · 0 SUPERVIVIENTES
TOTAL    = 13 de 13 MUERTAS · 0 SUPERVIVIENTES

Única superviviente intermedia: M4 (PUT retroactivo) en su forma literal, cerrada con dec06_07b
  (PUT con destination_farm_id nulo explícito sobre un histórico sin destino) — no se relajó
  ninguna prueba ni se cambió el código de producto.

Estado tras restaurar: la única diferencia rastreada en el árbol de trabajo es
backend/tests/test_b2_dec06_chick_dispatch_destination.py (dec06_07b, añadido tras M4); ninguna
mutación quedó aplicada y ninguna prueba se relajó para obtener verde.
```

La regresión completa y los E2E posteriores a las mutaciones están en
`S22-regresion-postmutacion-b2-backend.log` (backend), `S23-frontend-completo-b2.log` (frontend) y
`S24-e2e-postmutacion-b2.log` (E2E) — **PASS: backend 2488 passed, 60 skipped en 39m09 (S22); frontend 145 archivos, 965 passed + 1 skipped, tsc -b rc=0, vite build OK (S23); E2E spec024 4 passed, spec023 5, p05 8, spec021 9, p02 9, p04 9, p10 5, p18b 5, proceso-02 7 passed (S24)** —, y sus cifras en
la sección «Fase B2 — DEC-06 fase 1 (despacho de pollitos con granja destino)» de `TASK_CLOSURE_REPORT.md`.
