# Certificación de aislamiento entre empresas — maestros de máquinas y galpones

**Fecha:** 22-12-2026 · **Tarea:** GA-BREEDER-HATCHERY-OWNER-DECISIONS-AND-UAT-RECOVERY-04 · **Alcance:** certificación **local** (base de pruebas aislada). No se verificó en UAT ni en producción: UAT no responde.
**Producto:** filtro `_INQUILINO_POR_PADRE` (commit `6c1ff5b`, sin cambios en esta tarea) · **Pruebas nuevas:** `backend/tests/test_tenancy_masters_certification_04.py` (commit `fc65d1f`, 30 casos) · **Código de producto modificado: ninguno.**

## 1. Veredicto

```text
TENANT_A → OWN_MASTERS            = PASS
TENANT_B → OWN_MASTERS            = PASS
TENANT_A → TENANT_B_MASTER        = DENY (PASS)
```

Recursos cubiertos: `incubators`, `hatchers` y `houses` (las máquinas pertenecen a la empresa de su planta; el galpón, a la de su granja).

## 2. Requisitos del mandato y prueba que los cubre

| Requisito | Prueba (`test_cert04_…`) | Resultado |
|---|---|---|
| Listas: cada empresa ve solo lo suyo, en los dos sentidos | `listado_de_cada_empresa_solo_trae_lo_suyo` (×3 recursos) | PASS |
| Búsqueda con texto que casa un recurso ajeno | `la_busqueda_no_encuentra_la_fila_ajena` (×3) | PASS |
| Paginación: 30 filas ajenas y 2 propias; total y páginas | `el_total_y_las_paginas_ignoran_las_filas_ajenas` (×3) | PASS |
| Detalle directo por id ajeno → 404, en ambos sentidos | `detalle_de_la_fila_ajena_da_404_en_ambos_sentidos` (×3) | PASS |
| Cambio de empresa (SuperAdmin): sin contexto 0 filas; situado en A solo A; situado en B solo B | `superadmin_sin_contexto_ve_cero_filas`, `superadmin_situado_en_a_ve_solo_a`, `superadmin_situado_en_b_ve_solo_b` (×3) | PASS |
| Sesión de usuario: el claim `company_id` de otra empresa en el token se ignora (usuario no SuperAdmin) | `usuario_normal_no_cambia_de_empresa_con_el_claim` (×3) | PASS |
| Crear un hijo bajo un padre de otra empresa | `post_bajo_padre_ajeno_se_rechaza_y_no_deja_fila` (×3, con comprobación en base) | PASS |
| Usar el id ajeno al crear una operación (nacedora y galpón de otra empresa → BR-07) | `operacion_con_nacedora_de_otra_empresa_da_br07`, `operacion_con_galpon_de_otra_empresa_da_br07` | PASS |
| Control positivo: con ids propios la operación se acepta | `control_positivo_la_operacion_con_ids_propios_se_acepta` | PASS |

Ya existían y siguen en verde: 10 pruebas de `test_uat_breeder_hatchery_s2_masters_tenancy.py` y `…_houses_tenancy.py`, y la incubadora ajena en una operación (`test_master_reference_tenancy.py`).

## 3. Datos sin empresa propietaria verificable

- Un hijo cuyo padre no tiene empresa, o cuyo padre no existe, **queda oculto** (el filtro es cerrado). Además no puede darse por esquema: `farms.company_id` y `hatcheries.company_id` son NOT NULL y `houses.farm_id`, `incubators.hatchery_id` y `hatchers.hatchery_id` tienen clave foránea.
- Un SuperAdmin **sin contexto de empresa** ve 0 filas (nunca «todas»); la mutación que lo abría fue detectada (M04).
- No se creó ningún `company_id` nuevo ni se tocó el esquema.

## 4. Sensibilidad (mutaciones) — 8/8 detectadas

Cada mutación se aplicó después del commit de implementación `fc65d1f` y se restauró con `git restore --source=fc65d1f…` verificando `git diff --quiet` (rc=0). Evidencia: `T2-mutaciones-tenancy.log`.

| Id | Mutación | Pruebas que fallaron | Veredicto |
|---|---|---|---|
| M01 | Quitar `incubators` del filtro por padre | 6 | KILLED |
| M02 | Quitar `hatchers` del filtro por padre | 6 | KILLED |
| M03 | Quitar `houses` del filtro por padre | 6 | KILLED |
| M04 | Sin empresa en el contexto: no filtrar (abierto) | 3 | KILLED |
| M05 | Quitar `_verificar_padres` en la creación | 3 | KILLED |
| M06 | Total de paginación contado sin filtro de empresa | 6 | KILLED |
| M07 | No verificar la nacedora ajena en una operación | 1 | KILLED |
| M08 | Un usuario normal obedece el claim de empresa del token | 3 | KILLED |

Regresión posterior a las mutaciones (árbol idéntico a `fc65d1f`): **94 passed, 0 failed** en el conjunto de aislamiento (`T3-postmutacion-tenancy.log`). No se repitió la regresión completa: no cambió ningún archivo de producto.

## 5. Hallazgos fuera del alcance certificado (no corregidos)

| Id | Hallazgo | Severidad | Estado |
|---|---|---|---|
| SEC-04-01 | **Razas (`breeds`)**: sin `company_id`, `genetic_line_id` opcional y fuera del filtro por padre. Cualquier usuario con permiso de maestros lista todas las razas, incluidas las colgadas de líneas de otra empresa, y con permiso de edición/baja puede modificarlas por id. Verificado leyendo `backend/app/masters/models.py` (clase `Breed`), `router.py` (`register_crud("breeds", …)`) y `service.py` (no figura en `_INQUILINO_POR_PADRE`). La clasificación de `TENANT_RESOURCE_CLASSIFICATION.md` se contradice (global en un apartado, derivada de la línea en otro) | Media-alta (lectura y escritura cruzada de un catálogo) | **Pendiente de DEC-14**: decidir si la raza es catálogo compartido o de empresa; sin esa clasificación no se corrige |
| SEC-04-02 | `productive_phases` es global por diseño, pero cualquier usuario con permiso de maestros puede editarlo o darlo de baja (hallazgo de la auditoría de lectura; no probado con una prueba propia) | Media | Incluir en DEC-14 |
| SEC-04-03 | Crear un lote con una granja de otra empresa responde 403 y con una granja inexistente no valida: distingue lo ajeno de lo inexistente (`backend/app/lots/service.py:342-350`) | Baja | Corregir con el siguiente grupo que toque lotes |
| SEC-04-04 | Inconsistencia latente: `verificar_catalogo_de_empresa` trata `company_id` nulo como compartido y el filtro de maestros lo trata como oculto. Inalcanzable mientras la columna sea NOT NULL | Informativa | Registrada |
| SEC-04-05 | La ruta anidada `/masters/hatcheries/{id}/hatchers` con planta ajena dice «Incubadora no encontrada» (texto cosmético) | Cosmética | Registrada; está fijada como contrato |
| — | La ruta anidada de nacedoras no tiene prueba de SuperAdmin propia (sí las de galpones e incubadoras en `test_od14_productive_surfaces.py`) | Cobertura | Registrada |

## 6. Límites de esta certificación

Es una certificación local: la verificación en UAT (mismas comprobaciones con dos empresas reales de prueba) queda **bloqueada** hasta que el administrador restablezca el ambiente. Producción no se tocó.

## 7. Evidencia

`T1-tenancy-cert.log` (30 passed), `T2-mutaciones-tenancy.log` (8/8 KILLED), `T3-postmutacion-tenancy.log` (94 passed), `U1-sondeo-uat.txt`. Escaneo de secretos sobre los registros: 0 coincidencias.
