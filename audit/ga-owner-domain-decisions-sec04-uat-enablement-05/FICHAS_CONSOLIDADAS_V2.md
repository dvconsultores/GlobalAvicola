# Fichas de ratificación consolidadas (v2) — nueve decisiones + DEC-14

**Fecha:** 22-12-2026 · **Tarea:** GA-OWNER-DOMAIN-DECISIONS-SEC04-UAT-ENABLEMENT-05 · **Base:** `develop` `8e6070b` (pruebas en `543d833`)

> Este documento **complementa** `audit/ga-breeder-hatchery-owner-decisions-uat-recovery-04/RATIFICACION_PROPIETARIA.md` (fichas originales, que no se reemplazan) con tres cosas: (1) el resultado de buscar si algún contrato ya aprobado resuelve cada decisión, (2) el contrato de diseño que se propone para cada una, y (3) las condiciones previas para implementarla. **Una recomendación no es una aprobación. Ninguna decisión está ratificada ni lista para implementar.**

## 1. ¿Alguna decisión queda resuelta por un contrato ya aprobado?

**No. Ninguna de las nueve.** Se buscó en `specs/`, `docs/` y `audit/` (marcas RATIFIED, OD-xx, «aprobado») y las fichas de sesiones anteriores marcan las nueve como pendientes del Propietario (`specs/021-uat-hatchery-s1/spec.md:5`: «Ninguna decisión nueva está RATIFIED»; `audit/ga-uat-breeder-production-s1-hatchery-s2/DOMAIN_DECISIONS.md:3`: «PENDIENTE_PROPIETARIO»). Lo que existe son reglas **vecinas** que condicionan o apoyan por analogía:

| Decisión | Contrato vecino aprobado | Alcance real de ese contrato | Qué falta |
|---|---|---|---|
| DEC-02 | `GA-REM-005` (cantidades inmutables, `…MORTALITY-AND-BIRD-BALANCE.md:420`) y `OD-19 §18` (huevos/incubación `BLOCKED_BY_R-161`, `…INTERNAL-REVERSAL…:39`); `SPEC 018 D-31` admite corregir solo la fosa PRE-CARGA | Es una **prohibición** ratificada, no una autorización | **Choca con la decisión**: implementarla exige que la propietaria levante expresamente esas dos reglas |
| DEC-04 | `SPEC 021 B5`: si se declara máquina debe ser activa y de la planta | Regla de diseño, no obligatoriedad | Obligatoriedad en carga y transferencia |
| DEC-06 | `OD-10.b`: «el destino de un despacho se declara al crearlo» | Rige despachos **entre unidades**, no este evento | Qué es un destino válido; catálogo de externos |
| DEC-08 / DEC-13 | `BR-08`: granja y galpón «cuando aplique» | Regla base de la SPEC | Todo |
| DEC-09 | «UNKNOWN ≠ 0» (`SPEC 018`) y `OD-S2-03 / RR-29` (cada cantidad ≥ 0 y suma > 0) | Ratificadas, pero acotadas a cutover/BR-03 y a `bird_distribution` | Extenderlas a la recolección de reproductoras |
| DEC-10 / DEC-11 | Ninguno | — | Todo |
| DEC-12 | `SPEC 015 D3` (transporte opcional en salida de aves) y `OD-S2-02 / RR-28` (inspección de granja exige al menos un dato) | D3 solo salida de aves; RR-28 solo inspección de granja | Mínimo de la inspección de **transporte** |

**Las más cercanas a quedar cubiertas con una confirmación breve** (por analogía con reglas ya ratificadas, siempre con respuesta explícita de la propietaria): **DEC-12** (extender RR-28 a la inspección de transporte) y la parte común de **DEC-09** (rechazar la recolección sin ninguna cantidad, análoga a RR-29).

## 2. Contrato de diseño propuesto por decisión

### DEC-02 · Corrección de cantidades de huevos
Contrato: la corrección **no reescribe** el evento original. Exige: evento original inmutable; valor anterior y nuevo guardados; motivo y tipo obligatorios; actor y permiso propio; revisión por otro usuario; recálculo del inventario disponible; rechazo de saldos imposibles; control de operaciones posteriores que dependan del evento; asiento de auditoría. **Separación de campos.** *Corregible con seguridad (fase 1):* cantidades de eventos **aún no aprobados** y sin operaciones posteriores que dependan de ellos. *Requiere reversión o compensación (fase 2, aparte):* eventos aprobados, eventos con despacho→recepción→carga posteriores y las copias de cantidad de los lotes de trazabilidad de huevos. Precondición: **levantar explícitamente** `GA-REM-005` / `OD-19 §18` para ese alcance.

### DEC-04 · Máquina en carga y transferencia
Contrato: carga a incubadora exige una **incubadora** de la planta del evento; transferencia a nacedora exige una **nacedora** de la planta del evento (distintas, no intercambiables). Solo registros nuevos, con vigencia desde la fecha de entrada en vigor. Eventos y aperturas históricos sin máquina siguen legibles y editables. **No se generan identificadores artificiales** ni «máquina no identificada» salvo que la propietaria defina esa excepción con su justificación. El tope de transferencia sigue pendiente (`DECISIONES_PENDIENTES.md`, DEC-04).

### DEC-06 · Destino de pollitos
Contrato por tipo de destino: **granja propia** (fase 1, sin cambios de base de datos) o **destinatario externo** (fase 2, solo si el cliente confirma ventas a terceros). Alcance mínimo del catálogo de externos, si hiciera falta: empresa, nombre, identificación fiscal opcional, activo/inactivo; sin contactos, precios ni documentos; referenciado solo por el despacho. No se implementa sin ratificar el dominio. Depende de DEC-08 (el despacho exige hoy granja de origen).

### DEC-08 y DEC-13 · Ubicación del lote (solución conjunta)
La **planta incubadora** es la candidata a ubicación operativa del lote de incubadora. Modelo aditivo: columna opcional «planta» en lotes con enlace a plantas. Piezas: (1) **pertenencia**: la planta debe ser de la empresa del lote; (2) **lotes manuales**: pueden crearse con planta y siguen válidos con granja y galpón; (3) **carga inicial**: la planta se rellena desde la apertura (dato ya existente, no se adivina); (4) **lotes existentes**: quedan sin planta y legibles hasta que una persona autorizada la asigne; (5) **conflicto lote/evento**: un evento nuevo debe ser de la planta del lote; si la contradice se rechaza; si no la indica, hereda la del lote; lotes con eventos en dos plantas se marcan para revisión sin reescribirlos; (6) **aislamiento**: pruebas de que una empresa no asigna ni usa plantas de otra. **No se usan granjas ficticias.**

### DEC-09 · Recolección: tres estados
`UNKNOWN` (ninguna cantidad informada): **se rechaza**. `KNOWN_ZERO` (ausencia de producción declarada de forma explícita): se acepta **solo si** el proceso productivo confirma que la jornada sin producción es legítima, y con marca explícita, nunca inferida. `POSITIVE_QUANTITY` (al menos un tipo con cantidad mayor que cero): siempre válida. Un registro cuantitativo **incompleto** (algún tipo sin dato) no se acepta como cero conocido: lo desconocido nunca se convierte en cero.

### DEC-10 y DEC-11 · Despacho de huevos (una sola solución)
Un solo contrato: **tipo de destino** (planta incubadora; centro de clasificación, cuya entidad real debe confirmar el cliente), **planta destino** (columna opcional nueva en los eventos, con enlace a plantas) y **transporte** (obligatorio cuando el huevo sale hacia la planta incubadora). La entidad de destino **no es una máquina**. Los registros históricos que guardan una máquina se leen deduciendo su planta, **sin transformarlos en masa ni corregirlos por coincidencia de nombres**. Excepciones operativas legítimas (por ejemplo, descarte o venta de huevo) deben preguntarse al cliente antes de fijar la obligatoriedad. No se agrega recepción automática en Incubadora.

### DEC-12 · Inspección de transporte (contrato reutilizable)
Un solo validador y un solo componente para el despacho de huevos y la salida de aves. **Información mínima que acredita una inspección válida:** al menos un parámetro de los seis existentes (estado de jaulas, densidad, temperatura, ventilación, higiene, duración) con valor válido dentro de su rango (por ejemplo, temperatura entre 0 y 50 °C). Un formulario vacío **no** cuenta como inspección. **La obligatoriedad depende del procedimiento aprobado:** ningún campo se hace obligatorio hasta que la propietaria indique cuáles exige el procedimiento real. `SPEC 015 D3` (transporte opcional en salida de aves) se conserva.

### DEC-14 · Razas
Ver `DEC14_RAZAS_Y_CATALOGOS_GLOBALES.md`: hallazgo SEC-04-01, alternativas A/B/C, contención mínima C-1/C-2 y preguntas.

## 3. Estado de cada decisión

Todas: `OWNER_RATIFICATION = PENDING` · `IMPLEMENTATION_READY = NO`. Detalle por fila en `MATRIZ_APROBACION_V2.csv`. Las condiciones previas y el orden están en `FASES_DE_IMPLEMENTACION.md`.
