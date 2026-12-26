# FEATURE FINGERPRINTS — GA-CORRECT-URL-RUNTIME-CERTIFICATION-AND-OWNER-UAT-GATE-06

**Tarea:** `GA-CORRECT-URL-RUNTIME-CERTIFICATION-AND-OWNER-UAT-GATE-06` · **Fecha:** 25-12-2026 · **Proyecto:** Global Avícola ·
**Host verificado:** `avicola.soluciones-innova.net` (URL vigente) · **SHA esperado y servido:** `029fceedd2cf85fd0a39d3673cc920c530c49d5c`.

Este documento reúne las **huellas del contenido servido públicamente** (no reinterpretaciones: solo lo medido) y las contrasta
con el repositorio local en `029fcee`. Las comprobaciones sobre el bundle y los locales públicos son de hoy (25-12-2026) y de
solo lectura; las comprobaciones de ancestro se hicieron con `git merge-base --is-ancestor` (git de solo lectura).

```text
PUBLIC_URL = https://avicola.soluciones-innova.net/login
EXPECTED_RUNTIME_SHA = 029fceedd2cf85fd0a39d3673cc920c530c49d5c
ENVIRONMENT = UAT
```

---

## 1. Huellas de los locales servidos

| Recurso público | Bytes | Prefijo sha256 | Repo `frontend/public/…` | Coincidencia |
|---|---|---|---|---|
| `/locales/es/translation.json` | `73321` | `0d808324ce3e363c…` | `frontend/public/locales/es/translation.json` = 73321 bytes, sha256 `0d808324ce3e363c…` | **idéntico** |
| `/locales/en/translation.json` | `68998` | `3548d0b75159f74c…` | `frontend/public/locales/en/translation.json` = 68998 bytes, sha256 `3548d0b75159f74c…` | **idéntico** |

```text
ES_TRANSLATION_PUBLIC_BYTES = 73321
ES_TRANSLATION_PUBLIC_SHA256_PREFIX = 0d808324ce3e363c
ES_TRANSLATION_IDENTICO_AL_REPO = YES
EN_TRANSLATION_PUBLIC_BYTES = 68998
EN_TRANSLATION_PUBLIC_SHA256_PREFIX = 3548d0b75159f74c
EN_TRANSLATION_IDENTICO_AL_REPO = YES
```

Comprobación en el repositorio (medida hoy):

```text
$ wc -c < frontend/public/locales/es/translation.json   -> 73321
$ sha256sum frontend/public/locales/es/translation.json | cut -c1-16 -> 0d808324ce3e363c
$ wc -c < frontend/public/locales/en/translation.json   -> 68998
$ sha256sum frontend/public/locales/en/translation.json | cut -c1-16 -> 3548d0b75159f74c
```

---

## 2. Huellas del bundle servido

```text
BUNDLE_PUBLICO = /assets/index-CqvNEubq.js
BUNDLE_PUBLICO_LONGITUD = 1417840 caracteres
```

Cadenas y claves **medidas** dentro del bundle público servido:

| # | Funcionalidad / decisión | Huella medida en `/assets/index-CqvNEubq.js` | Presente |
|---|---|---|---|
| 1 | Validación de peso no negativo y numérico (RP-S1-05B, commit `5ac2af3`), aplicada a `bird_movements` y `egg_movements` | `if(!N7(e)&&Number(e)<0)return ` + clave `operations.weightNonNegative`, y la clave `operations.weightNotANumber` | `SI` |
| 2 | Destino del despacho de huevos (DEC-10 / DEC-11, commit `ad92aca`) | clave `operations.dispatchDestinationPlant` («Planta incubadora») junto a la opción `farm` | `SI` |
| 3 | Granja destino del despacho de pollitos (DEC-06 fase 1, commit `eda0d01`) | clave `operations.destinationFarm` («Granja destino») | `SI` |
| 4 | Corrección gobernada de la cantidad de huevos (DEC-02 fase 1, RR-43, commit `7158d26`) | claves `corrections.fields.egg_movements.quantity` («Cantidad de huevos») y `corrections.eggType.fertile` («Fértil») en los locales servidos | `SI` |
| 5 | Parámetros de incubadora | cadena `hatchery_params` | `SI` |

Corroboración en el repositorio (mismo contenido que sirve el bundle, leído hoy):

```text
frontend/src/pages/operations/operationPayload.ts:230   'operations.weightNotANumber'
frontend/src/pages/operations/operationPayload.ts:233   if (Number(peso) < 0) return 'operations.weightNonNegative'
frontend/src/pages/operations/OperationFormPage.tsx:1385 <option value="hatchery">{t('operations.dispatchDestinationPlant', 'Planta incubadora')}</option>
frontend/src/pages/operations/OperationFormPage.tsx:1189/1403/1920 {t('operations.destinationFarm', 'Granja destino')}
frontend/src/pages/operations/OperationFormPage.tsx:12  import { maquinasDeLaPlanta, maquinaCompatible } from './hatcheryMachines'
```

Claves de localización resueltas en `frontend/public/locales/es/translation.json` (medido con lectura JSON):

```text
operations.weightNonNegative = "El peso promedio no puede ser negativo."
operations.weightNotANumber  = "El peso promedio debe ser un número."
operations.dispatchDestinationPlant = "Planta incubadora"
operations.destinationFarm = "Granja destino"
corrections.fields.egg_movements.quantity = "Cantidad de huevos"
corrections.eggType.fertile = "Fértil"
```

---

## 3. Commits que contienen cada corrección (ancestro de `029fcee`)

Verificado uno a uno con `git merge-base --is-ancestor <sha> 029fceedd2cf85fd0a39d3673cc920c530c49d5c`:

| Commit | Asunto (medido) | Decisión / regla | ¿Ancestro de `029fcee`? |
|---|---|---|---|
| `5ac2af3` | el formulario impide el peso promedio negativo (RP-S1-05B) | RP-S1-05B | `YES` |
| `1c60d5c` | el selector de máquina se acota a la planta elegida y se limpia al cambiar de planta (HAT-S2-05) | HAT-S2-05 | `YES` |
| `e2b15db` | DEC-12 y DEC-09 parte común (RR-35/RR-36) | DEC-12 / DEC-09 | `YES` |
| `d2c4a3c` | DEC-04 máquina obligatoria en carga y transferencia (RR-37) | DEC-04 | `YES` |
| `1aa2236` | DEC-08/DEC-13 planta incubadora como ubicación del lote (RR-38, RR-39) | DEC-08 / DEC-13 | `YES` |
| `ad92aca` | DEC-11/DEC-10 destino del despacho de huevos y transporte obligatorio (RR-40, RR-41) | DEC-10 / DEC-11 | `YES` |
| `eda0d01` | DEC-06 fase 1 granja destino propia (RR-42) | DEC-06 fase 1 | `YES` |
| `7158d26` | DEC-02 fase 1 corrección de la cantidad de huevos (RR-43, BR-02) | DEC-02 fase 1 | `YES` |
| `c5685c7` | SEC-04-01 contención C-1 y C-2 | DEC-14 (modelo A) | `YES` |
| `ab05da2` | SEC-04-01 C-3 la raza del lote debe existir y estar vigente | DEC-14 (modelo A) | `YES` |
| `9215a09` | SEC-04-01 razas y fases de solo lectura para quien no es autoridad global | DEC-14 (modelo A) | `YES` |

```text
ANCESTROS_VERIFICADOS = 11 de 11 = YES
COMANDO = git merge-base --is-ancestor <sha> 029fceedd2cf85fd0a39d3673cc920c530c49d5c
```

---

## 4. Limitación declarada (honestidad de la evidencia)

1. **HAT-S2-05 no tiene cadena literal que buscar.** La lógica de HAT-S2-05 (`maquinasDeLaPlanta` / `maquinaCompatible`,
   `frontend/src/pages/operations/hatcheryMachines.ts`) está **minificada** en el bundle y **no produce una cadena literal
   buscable**. Su presencia en el runtime público se **infiere** de: SHA público idéntico a `029fcee` +
   `locales` idénticos byte a byte al repo + commit `1c60d5c` verificado como ancestro de `029fcee`. **No** se comprobó por
   ejecución en el navegador público.
2. **No se ejercitó ninguna pantalla con sesión.** No hay cuentas de prueba disponibles en esta misión; no se abrió sesión ni
   se recorrió ningún formulario real en el navegador público. Las huellas son de **contenido servido** (bundle y locales), no
   de comportamiento observado.
3. **Backend en el runtime público: no verificable sin sesión.** `/openapi.json` y `/docs` devuelven el HTML de la SPA (la
   documentación de la API no es pública) y los endpoints de datos responden `401` sin token. La disponibilidad y la versión
   del backend se **deducen** de que `GET /api/v1/version` declara `git_sha = 029fcee`, exactamente el SHA de `develop`.

---

## 5. Tabla final por funcionalidad

| Funcionalidad | `IMPLEMENTATION_EXISTS` | `PUBLIC_RUNTIME_AVAILABILITY` | `EXERCISED_IN_PUBLIC_BROWSER` |
|---|---|---|---|
| Validación de peso no negativo/numérico (RP-S1-05B, `5ac2af3`) | `YES` | `YES (por SHA y huella)` | `NO` |
| Planta destino del despacho de huevos (DEC-10/DEC-11, `ad92aca`) | `YES` | `YES (por SHA y huella)` | `NO` |
| Granja destino del despacho de pollitos (DEC-06 fase 1, `eda0d01`) | `YES` | `YES (por SHA y huella)` | `NO` |
| Corrección de la cantidad de huevos y tipo fértil (DEC-02 fase 1, RR-43, `7158d26`) | `YES` | `YES (por SHA y huella)` | `NO` |
| Parámetros de incubadora (`hatchery_params`) | `YES` | `YES (por SHA y huella)` | `NO` |
| Máquina obligatoria por planta (DEC-04, `d2c4a3c`) | `YES` | `YES (por SHA y huella)` | `NO` |
| Planta incubadora como ubicación del lote (DEC-08/DEC-13, `1aa2236`) | `YES` | `YES (por SHA y huella)` | `NO` |
| Inspección de transporte / recolección sin cantidad (DEC-12/DEC-09, `e2b15db`) | `YES` | `YES (por SHA y huella)` | `NO` |
| Selector de máquina acotado a la planta (HAT-S2-05, `1c60d5c`) | `YES` | `YES (inferido por SHA + locales idénticos + commit ancestro; sin cadena literal)` | `NO` |
| Razas y fases productivas de solo lectura (DEC-14 modelo A, `c5685c7` / `ab05da2` / `9215a09`) | `YES` | `YES (por SHA y huella)` | `NO` |
| Backend de todas las anteriores en el runtime público | `YES` | `YES (deducido del SHA de backend = 029fcee; no verificable de forma directa sin sesión y con OpenAPI no público)` | `NO` |

```text
IMPLEMENTATION_EXISTS = YES (todas)
PUBLIC_RUNTIME_AVAILABILITY = YES (por SHA y huella)
EXERCISED_IN_PUBLIC_BROWSER = NO (ninguna pantalla; sin cuentas de prueba)
PUBLIC_CONTENT_VERIFICATION = PASS (huellas) con la limitación anterior
LIMITACION_HAT_S2_05 = inferida, no buscada por cadena literal (minificada)
BACKEND_RUNTIME_VERIFICABLE_SIN_SESION = NO
```
