# C · Prueba de sensibilidad (mutaciones) de DEC-02 fase 1

```text
FASE = C (DEC-02 fase 1: la cantidad de las filas de huevos de una recolección no aprobada se corrige con traza)
IMPL_SHA = 7158d26  (7158d26b849c55aaead95c035593d7f8b79f0ef3 · rama develop · aún sin push al escribir esto)
RULES = RR-43 «La corrección de la cantidad de huevos solo se admite en la recolección de huevos» · BR-02 saldo de huevos imposible
SUITE_BACKEND = backend/tests/test_c_dec02_egg_quantity_correction.py (20 casos: dec02_01..dec02_20)
SUITE_FRONTEND = frontend/src/pages/review/__tests__/c.dec02.eggQuantityCorrection.test.tsx (7 casos) + frontend/src/utils/__tests__/correctionFields.test.ts (1 caso nuevo: campo de submovimiento de huevos)
MUTACIONES_EJECUTADAS = 16 (backend M1..M11 · frontend F1..F5)
RESULTADO = 15 de 16 MUERTAS · 1 SUPERVIVIENTE EQUIVALENTE (M4)  (F4 y F5 sobrevivieron a vitest —mockea react-i18next— y quedaron MUERTAS en el E2E spec025, caso E2E-DEC02-04)
SIN MIGRACIÓN = cabeza Alembic k6f7a8b9c0d1 · rutas 244 · tablas 65
```

Método: cada mutación se aplicó sobre el árbol de trabajo partiendo de `IMPL_SHA` y se **restauró** con
`git restore --source=7158d26b849c55aaead95c035593d7f8b79f0ef3 -- <archivo>` antes de la siguiente. Una mutación
se declara **MUERTA** cuando la suite dirigida pasa de verde a rojo; la prueba que la mata se nombra en la última
columna. No se modificó ni se añadió ninguna prueba y no se hizo `git add` ni commit. **Estado verificado al
redactar este documento:** `git diff --stat` (backend, frontend y `e2e`) **vacío** — ninguna mutación quedó
aplicada y el árbol es idéntico a `7158d26b849c55aaead95c035593d7f8b79f0ef3`.

## Backend — `backend/tests/test_c_dec02_egg_quantity_correction.py`

Archivo mutado: `backend/app/corrections/service.py` (único archivo tocado). Línea base sin mutar: **20 passed**.

| # | Archivo | Mutación | Resultado | Pruebas que la matan |
|---|---|---|---|---|
| M1 | `service.py` | **`RR-43` nunca se lanza**: en `_corregir_submovimiento` la condición `tabla == "egg_movements" and event.event_type != EventType.EGG_COLLECTION` pasa a `False`; la cantidad de las filas de huevos de un despacho o de una recepción en incubadora vuelve a corregirse. | **MUERTA** | `dec02_08`, `dec02_09`, `dec02_20` |
| M2 | `service.py` | **Sin comprobación de saldo (`BR-02`)**: la condición del bloque de saldo fértil pasa a `False`; bajar una fila fértil por debajo de lo ya despachado se acepta. | **MUERTA** | `dec02_05` |
| M3 | `service.py` | **`BR-02` aplicada también a filas no fértiles**: se quita `getattr(fila, "egg_type", None) == "fertile"`; bajar la fila sucia con saldo fértil cero se rechaza. | **MUERTA** | `dec02_07` |
| M4 | `service.py` | **`BR-02` también se evalúa al subir**: `valor is not None and valor < (valor_previo or 0)` pasa a `valor is not None and True`. **Sobrevive como mutante EQUIVALENTE**: al subir, `bajada = (valor_previo or 0) - valor` es **negativa**, de modo que `saldo - bajada` crece y **nunca** resulta `< 0`; la condición `valor < previo` es redundante con la fórmula del veredicto y el mutante no es distinguible por el comportamiento observable de la fase 1 (en `dec02_06`, subir 100→150 con saldo 10 da `10 - (-50) = 60 >= 0`). No requiere test y no se añadió ninguno. | **SURVIVED (equivalente)** | ninguno (20/20 pasan) |
| M5 | `service.py` | **Off-by-one en el umbral**: `if saldo - bajada < 0` pasa a `<= 0`; bajar hasta el saldo exacto (saldo cero) se rechaza. | **MUERTA** | `dec02_06`, `dec02_13` |
| M6 | `service.py` | **El selector lista filas de huevos para cualquier evento**: en `campos_corregibles_de_evento` la condición `event.event_type == EventType.EGG_COLLECTION` pasa a `True`; un despacho de huevos ofrece sus filas como corregibles. | **MUERTA** | `dec02_16` |
| M7 | `service.py` | **`_campos_admitidos` ya no salta `egg_movements` para eventos que no son recolección**: la guarda del bucle pasa a `False`; el mensaje de campos admitidos de un despacho ofrece filas de huevos. | **MUERTA** | `dec02_19` |
| M8 | `service.py` | **`SUBMOV_CORREGIBLES["egg_movements"]` pasa a `{"quantity", "egg_type"}`**: el tipo de huevo se vuelve corregible, en contra del alcance ratificado (solo `quantity`). | **MUERTA** | `dec02_11`, `dec02_16` |
| M9 | `service.py` | **`RR-43` evaluada después de buscar la fila**: se desactiva la guarda original (`False`) y se inserta la misma guarda justo después del bloque `if fila is None ...: raise HTTPException(...)`; un `egg_movements[<id>]` inexistente sobre un despacho responde `400` en lugar de `RR-43`. | **MUERTA** | `dec02_20` |
| M10 | `service.py` | **El valor original no se guarda**: en el `CorrectionLog`, el valor anterior se devuelve `None` cuando `tabla == "egg_movements"`; el original deja de quedar inmutable en la traza. | **MUERTA** | `dec02_01`, `dec02_17` |
| M11 | `service.py` | **La fila no se escribe para huevos**: `setattr(fila, campo, valor)` solo si `tabla != "egg_movements"`; la corrección responde y deja rastro pero la cantidad de la fila no cambia. | **MUERTA** | `dec02_01`, `dec02_04`, `dec02_06`, `dec02_07`, `dec02_13` |

## Frontend — `frontend/src/pages/review/__tests__/c.dec02.eggQuantityCorrection.test.tsx` y `frontend/src/utils/__tests__/correctionFields.test.ts`

Archivos mutados: `frontend/src/utils/correctionFields.ts`, `frontend/src/pages/review/CorrectionForm.tsx` y
`frontend/public/locales/es/translation.json`. Línea base sin mutar: **2 archivos / 11 pruebas passed**.

| # | Archivo | Mutación | Resultado | Pruebas que la matan |
|---|---|---|---|---|
| F1 | `correctionFields.ts` | **El patrón de submovimiento deja de aceptar huevos**: a `SUBMOVIMIENTO` se le quita la alternativa `egg_movements` (queda solo `bird_movements` y `feed_movements`); `egg_movements[7].quantity` deja de describirse con etiqueta traducida y fila y el nombre crudo llega al selector y al historial. | **MUERTA** (vitest) | `c.dec02 (a)` describirCampo, `(a)` historial, `(b)` selector, `(f)` en inglés y `correctionFields` › submovimiento (5 fallos) |
| F2 | `CorrectionForm.tsx` | **Sin rama de huevos en `etiquetaCampo`**: `claveFila` es siempre `'corrections.sex'`; la fila de huevos se rotula con el sexo del ave (`corrections.sex.fertile`). | **MUERTA** (vitest) | `c.dec02 (b)` selector, `(f)` en inglés (2 fallos) |
| F3 | `CorrectionForm.tsx` | **La cantidad vacía se enviaría**: `VACIOS_PERMITIDOS` admite también `egg_movements\[\d+\]\.quantity`; el formulario envía la cantidad de huevos vacía en lugar de dar el error inline. | **MUERTA** (vitest) | `c.dec02 (d)` cantidad vacía (1 fallo) |
| F4 | `frontend/public/locales/es/translation.json` | **Etiqueta española distinta de la ratificada**: `corrections.fields.egg_movements.quantity` pasa de `"Cantidad de huevos"` a `"Cantidad"`. **Sobrevive a vitest** porque las dos suites dirimidas **mockean `react-i18next`** con su propio diccionario (`vi.mock('react-i18next', ...)`, `DICC` local; `grep -n "translation.json"` sin coincidencias en ambos archivos) y fijan la etiqueta en el código de la prueba; **queda MUERTA en el E2E `e2e/spec025-dec02-correccion-huevos.spec.ts`**, que no mockea i18n y hace que el navegador pida `/locales/es/translation.json` real (el selector ofrece «Cantidad · fila 8 (Fértil)» en lugar de «Cantidad de huevos · fila 8 (Fértil)»). | **MUERTA** (E2E spec025) | `E2E-DEC02-04` («la pantalla de corrección rotula las filas de huevos por su tipo») |
| F5 | `frontend/public/locales/es/translation.json` | **Tipo sucio en femenino**: `corrections.eggType.dirty` pasa de `"Sucio"` a `"Sucia"`. **Sobrevive a vitest** por el mismo motivo (mock de i18n); **queda MUERTA en el E2E spec025** contra el recurso real (el selector ofrece «Cantidad de huevos · fila 9 (Sucia)» en lugar de «… (Sucio)»). | **MUERTA** (E2E spec025) | `E2E-DEC02-04` |

## Totales

```text
BACKEND  = 11 mutaciones (M1..M11) · 10 MUERTAS · 1 SUPERVIVIENTE EQUIVALENTE (M4)
FRONTEND = 5 mutaciones (F1..F5)   · 5 MUERTAS (F1..F3 por vitest · F4 y F5 por el E2E spec025)
TOTAL    = 15 de 16 MUERTAS · 1 EQUIVALENTE (M4)

M4 (BR-02 también al subir) es EQUIVALENTE, no una laguna de pruebas: al subir, la bajada es
  negativa y `saldo - bajada` nunca es < 0, así que la condición `valor < previo` es redundante
  con la fórmula del veredicto. No requiere test, no se relajó ninguna prueba y no se cambió
  código de producto.

F4 y F5 sobrevivieron a las suites de vitest porque ambas sustituyen `react-i18next` por un mock
  con su propio diccionario; la cobertura del binomio recurso↔componente la aporta el E2E
  `e2e/spec025-dec02-correccion-huevos.spec.ts` (caso `E2E-DEC02-04`), que ejecuta los locales
  reales del navegador. No se añadieron ni modificaron pruebas.

Estado tras restaurar: `git restore --source=7158d26b849c55aaead95c035593d7f8b79f0ef3 -- <archivo>`
  tras cada mutación, con `git diff --stat` VACÍO verificado; árbol de trabajo idéntico a
  7158d26b849c55aaead95c035593d7f8b79f0ef3. Sin `git add`, sin commit, sin cambios en pruebas.
```

Los registros completos de las mutaciones están en `C-mutaciones-backend.log` (M1..M11, con el parche exacto
de cada una y el análisis del mutante equivalente M4) y `C-mutaciones-frontend.log` (F1..F5, con la primera
pasada contra vitest y la segunda de F4/F5 contra el E2E spec025). La regresión completa y los E2E posteriores
a las mutaciones están en `S27-regresion-postmutacion-c-dec02-backend.log` (backend),
`S28-frontend-postmutacion-c-dec02.log` (frontend) y `S29-e2e-postmutacion-c-dec02.log` (E2E) — **PASS:
backend 2508 passed, 60 skipped en 38m18 (S27); frontend 146 archivos, 972 passed + 1 skipped, tsc -b rc=0,
vite build OK (S28); E2E spec025 4 passed, proceso-03 7, p18a 3, spec020 4, spec023 5, spec024 4, spec020c 2,
spec020b 8, todos RC=0 (S29)** —, y sus cifras en la sección «Fase C — DEC-02 fase 1 (corrección de cantidades
de huevos de una recolección no aprobada)» de `TASK_CLOSURE_REPORT.md`.
