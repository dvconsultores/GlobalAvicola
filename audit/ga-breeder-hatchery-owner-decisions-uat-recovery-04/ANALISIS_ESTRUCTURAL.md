# Anexo técnico — análisis estructural de las nueve decisiones

**Fecha:** 22-12-2026 · **Base:** `develop` `9885c21` · Rutas relativas al repositorio. Evidencia obtenida por lectura del código; ningún dato de UAT ni de producción fue consultado.

## 1. DEC-08 / DEC-13 — Lotes de incubadora y planta

| Aspecto | Hallazgo | Evidencia |
|---|---|---|
| Tipo de lote | No existe LOT_TYPE ni INCUBATOR_PLANT; el tipo es `Lot.bird_type = hatchery` | `backend/app/masters/models.py:34-38` |
| Columnas de ubicación del lote | `farm_id`, `house_id`, `area_id` (todas opcionales). **No existe `lots.hatchery_id`** | `backend/app/masters/models.py:278-330` |
| Planta de un lote de carga inicial | Solo en `hatchery_openings` (`lot_id` único, `hatchery_id` NOT NULL) | `backend/app/cutover/models.py:155-169` |
| Lote de carga inicial | Nace con `farm_id` y `house_id` en NULL | `backend/app/cutover/service.py:538-545`; plantilla v4 sin `farm_code` ni `house_name`: `backend/app/cutover/contracts.py:366` |
| Planta de un evento | `hatchery_params.hatchery_id` (opcional, por fila de evento) | `backend/app/operations/models.py:231-246` |
| ¿Se compara planta del evento con la del lote? | **No.** Dos eventos del mismo lote en plantas distintas se aceptan con 201 | `backend/app/operations/validators.py:1343` ("no exige planta"); `backend/app/tenancy.py:139-155` solo valida empresa |
| Dónde se exige ubicación | `validate_farm_house` exige granja y galpón del lote en `egg_reception_hatchery` y `chick_dispatch` (BR-08) | `backend/app/operations/validators.py:1316-1334`; reproducido en `backend/tests/test_uat_hatchery_s1_closure.py:67-112` |
| Visualización | Precedencia: planta del evento → planta de la máquina → granja del evento → granja del lote → planta de la apertura | `backend/app/operations/enrichment.py:200-212`; fijado por `test_uat_hatchery_s1_identity.py:142` |
| Filtros por granja | `GET /lots?farm_id=` y `predicado_de_granja` usan `Lot.farm_id`; un lote de planta sin granja no aparece al filtrar | `backend/app/lots/service.py:~257`; `backend/app/operations/enrichment.py:48-56` |
| Emparejamiento huevo-incubadora | Casa por `Lot.farm_id == destination_farm_id`; sin granja en el lote no hay vínculo automático | `backend/app/operations/service.py:460-471, 517` |
| Alcance por unidad de negocio y reportes | No dependen de la granja del lote (van por tipo de ave y empresa) | `backend/app/business_units/scope.py:72-96` |
| Datos de prueba | Lotes QA de incubadora con granja "QA-INC-F1" que hace de planta; sin marca LEGACY | `backend/seeds/qa_integral_dataset.py:214,276` |

**Conclusión.** Sin migración solo se puede resolver derivando la planta de la apertura (solo lotes de carga inicial) o del primer evento con planta (frágil: depende del orden, no sirve si el primer evento no la trae, no se puede filtrar ni indexar). Lo robusto es una columna opcional `lots.hatchery_id` con enlace a plantas (hay precedente de columna opcional en lotes: `backend/alembic/versions/h8i9j0k1l2m3_add_hatchery_purpose_to_lots.py`), rellenada desde `hatchery_openings` y verificada en cada evento. Impacta: alta/edición de lote, cutover, validación en `operations/service.py`, `enrichment.py`, filtro de lotes por planta, formulario del lote y emparejamiento por destino. Tests que fijan hoy el comportamiento: `test_uat_hatchery_s1_closure.py`, `test_r194_hatchery_controls.py`, `test_uat_hatchery_s1_identity.py`, `test_uat_hatchery_s1_validations.py`, `test_r190_br08_contract.py`, `test_cutover_hatchery_v4*.py`, `test_cutover_v2_*.py`, `test_qa_integral_dataset.py`.

## 2. DEC-11 — Planta incubadora destino (ficha estructural)

| Campo | Valor |
|---|---|
| CURRENT_DB_FIELD | `hatchery_params.incubator_id` en la fila 0 de la tabla hija `hatchery_params` (no `operational_events`, no `extra_data`) — `backend/app/operations/models.py:233`; escribe `OperationFormPage.tsx:1309-1310` |
| CURRENT_FOREIGN_KEY | FK real a `incubators.id` (una **máquina**). `hatchery_id` (FK a plantas) existe en la fila pero el formulario de despacho no lo envía |
| CURRENT_SELECTOR | `GET /masters/incubators?limit=100` — `frontend/src/pages/operations/OperationFormPage.tsx:446, 1311`. La lista de plantas se carga (`:447`) pero no se usa en este selector |
| EXPECTED_ENTITY | `Hatchery` (planta incubadora), `company_id` NOT NULL — `backend/app/masters/models.py:106` |
| HISTORICAL_VALUES | Los despachos creados desde el formulario pueden traer `incubator_id`. Ningún test, E2E ni seed los genera (los seeds usan `destination_farm_id`). **El conteo real exige consultar la base de UAT o producción: no verificado** |
| MIGRATION_REQUIRED | Sí, aditiva: `operational_events.destination_hatchery_id` nullable, FK a `hatcheries.id` (junto a `destination_farm_id`/`destination_plant_id`, que ya viven ahí) |
| Otras columnas de destino | `destination_plant_id` apunta a `processing_plants` (planta de beneficio de aves, solo `bird_exit`): **no** es la planta incubadora — `backend/app/masters/models.py:417` |
| Consumidores del valor | Ninguno útil: no hay reporte, exportación ni SAP que lo lea; `enrichment.py:29-31, 176-205` no lo rotula para despachos de huevos |

**Propuesta técnica (solo diseño, no implementada).**
- *Esquema:* columna nullable `destination_hatchery_id` + FK nombrada `fk_operational_events_destination_hatchery_id`, sin relleno (mismo patrón que `feed_movements.phase_id` en `i4d5e6f7a8b9`). Cabeza Alembic actual: `i4d5e6f7a8b9`; cabeza fijada en `backend/tests/test_population_invariant.py:426` y `backend/tests/test_company_catalog.py:276`; el guardián de rutas (244) no cambia si no hay rutas nuevas.
- *Lectura de datos anteriores:* `coalesce(destination_hatchery_id, planta de la máquina en hatchery_params[0].incubator_id)`; no se transforman filas.
- *Coexistencia:* el servidor acepta ambos formatos durante una versión; el formulario nuevo escribe la columna nueva y deja de ofrecer máquinas en ese selector.
- *Código a tocar:* esquemas `OperationalEventCreate` y su espejo de actualización (`backend/app/operations/schemas.py:179, 265`), `verificar_catalogos_del_evento` (`backend/app/tenancy.py:128-151`), `MAESTROS_POR_TIPO_DE_EVENTO` de correcciones (`backend/app/corrections/service.py:603-616`), emparejamiento `_recepcion_en_el_destino_declarado` (`backend/app/operations/service.py:477-511`) si se quiere emparejar por planta.
- *Pruebas de integración:* crear despacho con planta propia (201), con planta de otra empresa (rechazo), lectura de un despacho anterior con máquina (planta deducida), despacho anterior sin dato (legible), edición de un despacho anterior sin exigir el campo nuevo, cabeza Alembic.
- *Reversión:* `downgrade` elimina la columna; si contiene datos aborta con mensaje (patrón de `x4y5z6a7b8c9_birth_classification.py`).

## 3. DEC-02 — Correcciones de cantidades de huevos

**Tres mecanismos existentes, ninguno cubre huevos:** (1) corrección de campo (`backend/app/corrections/`, tabla `correction_logs`, genérica por `field_name`, permiso `corrections:correct`, motivo ≥ 5 caracteres, tipo obligatorio RR-27, estados REGISTERED/PENDING_REVIEW/IN_REVIEW/RETURNED/REJECTED, sin aprobación propia: aplica en el acto y luego rige la revisión ordinaria con BR-14); solo permite `bird_movements` y `feed_movements` (`corrections/service.py:505`, regex `:628`). (2) Reverso interno (`backend/app/reversals/`, OD-19): bloquea explícitamente EGG_COLLECTION, EGG_CLASSIFICATION, EGG_RECEPTION_CLASSIFICATION, EGG_DISPATCH, EGG_RECEPTION_HATCHERY, INCUBATION_LOAD, OVOSCOPY y TRANSFER_TO_HATCHER (`reversals/service.py:42-46, 108-109`; test `test_internal_reversal.py:324`). Los saldos de huevos (`validators.py:157, 189`) no restan contrapartidas: un reverso **sumaría**. (3) Corrección formal de apertura (`backend/app/cutover/opening_corrections.py`): único camino gobernado sobre la fosa PRE-CARGA. `OperationalEventUpdate` excluye `egg_movements` y `hatchery_params` (`operations/schemas.py:197`), por lo que las cantidades de huevos son inmutables.

| Operación | CORRECTABLE_FIELDS | INVENTORY_EFFECT | DEPENDENT_OPERATIONS | AUDIT_REQUIREMENT | APPROVAL_REQUIREMENT |
|---|---|---|---|---|---|
| Recolección | `egg_movements.quantity` (solo fértil cuenta) | Suma al saldo de huevos del lote | Despachos del lote (BR-02) | Motivo, tipo, original y corregido | Revisión por otro usuario |
| Clasificación / ovoscopia | `egg_movements.quantity` por clase | Ninguno (solo exige una clase > 0) | Solo reportes | Igual | Revisión ordinaria |
| Despacho de huevos | `egg_movements.quantity` (fértil) | Resta saldo de huevos | `EggBatch.quantity_dispatched` (copia congelada) | Igual | Revisión por otro usuario |
| Recepción en Incubadora | `egg_movements.quantity`; `egg_storage.eggs_received` | Suma al saldo de incubadora | Cargas (BR-03); `EggBatch.quantity_received` | Igual | Revisión por otro usuario |
| Carga | `hatchery_params.quantity_loaded` | Resta saldo de incubadora | Ninguno por saldo | Igual | Revisión por otro usuario |
| Transferencia a nacedora | `hatchery_params.quantity_transferred` | **Sin validador de saldo** (solo > 0) | Ninguno; solo reporte de apertura | Igual | Revisión ordinaria |
| Nacimiento | `bird_movements.quantity`, `chicks_healthy`, `chicks_weak` | Suma aves y viables | Despachos, mortalidad, descartes | **Ya corregible** por el mecanismo de aves | Ya existente |
| Mortalidad / descarte / despacho de pollitos | `bird_movements.quantity` | Resta aves y viables | `ChickBatch.quantity_dispatched` | **Ya corregible** | Ya existente |

**Extensión sin migración:** en esquema sí (`field_name` es texto y el evento va por `event_id`); en código hay que ampliar el regex y `SUBMOV_CORREGIBLES` (`corrections/service.py:505, 628`), el selector de campos, la etiqueta i18n y añadir una revalidación de saldo análoga a `_revalidar_cantidad_de_aves` (`:198`). La vía del reverso exige reescribir los dos saldos de huevos y ampliar `efectuar_reverso_si_procede` (`reversals/service.py:166-226`): es la Fase 2.

## 4. DEC-04 — Máquinas

- `validate_minimos_de_incubadora` no exige máquina ni planta; para la carga no existe ningún mínimo, solo cantidad y saldo (BR-03) — `backend/app/operations/validators.py:323, 1337-1366`.
- `validate_equipos_de_incubacion` comprueba que la máquina exista, esté activa y sea de la planta **solo si `hatchery_id` viene informado**: una máquina enviada sin planta no se contrasta con ninguna planta (queda solo la comprobación de empresa) — `validators.py:1369-1389`, `service.py:1085-1087`. Es la brecha que cierra «tomar la planta de la máquina».
- Carga inicial histórica: vive en `hatchery_openings` (`incubator_id` y `hatcher_id` opcionales, `cutover/models.py:170-171`), no pasa por `create_event`; `validate_cutover_date` (CUT-GL-02) impide eventos con fecha igual o anterior al corte. Una regla sobre eventos nuevos no la afecta.
- Marca de históricos: no existe un indicador en `operational_events`. Bastan `Lot.origin`, `OpeningBalance.cutover_datetime` o una fecha de vigencia de la regla; un indicador nuevo sí exigiría migración.
- Pruebas que hoy aceptan cargas y transferencias sin máquina (se tendrían que actualizar): `test_egg_incubation_concurrency.py:206`, `test_r194_hatchery_controls.py`, `test_uat_hatchery_s1_closure.py`, `test_cutover_v2_continuity.py`.

## 5. DEC-06 — Despacho de pollitos

- `destination_farm_id` es opcional en `chick_dispatch` (`backend/app/operations/models.py:121`, `schemas.py:179,265`). `POST /lots/chick-batches` ya exige un lote destino (`lots/schemas.py:274-290`; test `test_uat_hatchery_s1_validations.py::test_el_despacho_de_pollitos_exige_destino`), pero no registra salida de inventario.
- El vínculo `ChickBatch` automático solo se crea si `destination_farm_id` coincide con la granja de un lote con recepción (`operations/service.py:496-508, 634`).
- **No existe maestro de clientes ni de destinos externos.** Los candidatos cercanos son `Supplier` y `ProcessingPlant`, con otro propósito (`masters/models.py`).
- No se generan guías ni documentos: solo se adjuntan evidencias (`operations/router.py:24`) y el texto libre `extra_data.sanitary_cert`.
- Origen: `docs/02-functional-spec.md:305-309` (§3.7.6, «Granja destino»).

## 6. DEC-09 y DEC-10 — Recolección y despacho de huevos

- **Recolección:** el esquema solo exige cantidad entera ≥ 0 por fila y admite lista vacía (`operations/schemas.py:63-72, 214`); no hay rama de reglas para `EGG_COLLECTION` (`operations/service.py:1105-1135`). Los demás procesos de huevo y aves ya rechazan el cero (despacho BR-02 `validators.py:311`, mortalidad BR-01). El formulario descarta filas ≤ 0 (`OperationFormPage.tsx:608`) y el peso promedio se ancla a la primera fila superviviente (`:610-613`): si todas son 0 el peso se pierde en silencio. La prueba que fija «vacío = válido» es de frontend: `frontend/src/pages/operations/__tests__/uatS1.requiredRules.test.ts:103`. El reporte de postura usa denominador fijo de 30 días (`reports/service.py:346`) y no distingue ausente de cero. La doctrina del proyecto es «vacío = desconocido, 0 = cero conocido» (SPEC 018 §10; `cutover/contracts.py:323`). **No hay evidencia escrita de que existan jornadas con cero.**
- **Despacho:** columnas `destination_farm_id`, `destination_plant_id` (aves) y `transport_id`, todas opcionales (`operations/models.py:121-123`); el formulario solo ofrece «Incubadora destino» y transporte (`OperationFormPage.tsx:1298-1360`). El despacho resta saldo de huevos y **no** crea recepción en Incubadora; solo existe el vínculo de trazabilidad `EggBatch` al emparejar con una recepción ya registrada (`operations/service.py:569-640`). Los despachos creados por la interfaz nunca se vinculan automáticamente porque no envían `destination_farm_id`; los seeds y pruebas sí lo envían (`test_traceability.py:50`, `qa_integral_dataset.py:176,185,278`).

## 7. DEC-12 — Inspección de transporte

- Tres representaciones: bloque en `bird_exit` (`OperationFormPage.tsx:1152-1190`), el mismo bloque en `egg_dispatch` (`:1335-1375`) y un evento aparte `transport_inspection` (`:1567-1604`, seis filas en `inspection_details`). La recepción en Incubadora guarda además `transport_temp_c` y `transport_duration_min`.
- Campos de `extra_data` (sin constante compartida): `transport_cage_condition`, `transport_density`, `transport_temperature` (0–50), `transport_ventilation`, `transport_hygiene`, `transport_duration_min`. El backend no los valida ni los lee (`operations/schemas.py:183, 269`).
- No existe estado del transporte (aprobado/rechazado), vigencia ni permiso propio; la auditoría es la genérica del evento. `extra_data` queda fuera de la corrección por campo (`corrections/service.py:545`). SPEC 015 D3: el transporte es opcional en salida de aves (`specs/015-breeder-cria-uat-s1/spec.md:11, 78`).
- Ninguna prueba fija el contenido de `extra_data.transport_*`: se puede definir el mínimo sin romper pruebas existentes.
