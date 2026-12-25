"""Pydantic schemas for operational events and movements."""
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator


# ============================================================
# Movement Schemas
# ============================================================

class BirdMovementSchema(BaseModel):
    model_config = {"from_attributes": True}
    sex: Optional[str] = None
    quantity: int = Field(default=0, ge=0)
    # `RP-S1-05B` (UAT Reproductoras/Incubadora S2): el peso promedio en gramos solo
    # admite valores finitos `>= 0`; ausente sigue siendo peso desconocido y `0` se
    # acepta. Un negativo (-999) se guardaba en la salida de aves.
    avg_weight: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    week_number: Optional[int] = None
    breed_id: Optional[int] = None
    source_house_id: Optional[int] = None
    target_house_id: Optional[int] = None


class PlanDeImportacion(BaseModel):
    """`GA-REM-042` · `R-152`: el plan de importación de abuelas (`docs/02 §3.4.1`), tipado y validado en el servidor.

    Vive en `OperationalEvent.extra_data["import_plan"]` (sin migración). Obligatorios: país, comprada, embarcada,
    recibida, mortalidad en traslado, fechas de salida y llegada; opcionales: condición de recepción, cuarentena (días
    y fecha fin) e inspección sanitaria inicial. La línea genética y el tipo de ave son del lote; la OC, el proveedor
    y el transporte van en sus columnas; las aves recibidas por sexo en `bird_movements`.
    """

    model_config = {"extra": "forbid"}

    origin_country: str = Field(..., min_length=1, max_length=100)
    purchased_total: int = Field(..., ge=1)
    shipped_total: int = Field(..., ge=1)
    received_total: int = Field(..., ge=0)
    transit_mortality: int = Field(..., ge=0)
    departure_date: date
    arrival_date: date
    reception_condition: Optional[str] = Field(default=None, max_length=500)
    quarantine_days: Optional[int] = Field(default=None, ge=0)
    quarantine_end_date: Optional[date] = None
    initial_health_inspection: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("reception_condition", "quarantine_end_date", "initial_health_inspection",
                     "quarantine_days", mode="before")
    @classmethod
    def _vacio_es_ausente(cls, valor):
        """`R-206` · C-02 (A): la cadena vacía de un **opcional** se comporta como ausente.

        Defensa en profundidad — clientes antiguos que aún envían `''` no reciben
        400 «Input should be a valid date». Los campos obligatorios no se relajan.
        """
        if isinstance(valor, str) and valor.strip() == "":
            return None
        return valor


class EggMovementSchema(BaseModel):
    model_config = {"from_attributes": True}
    egg_type: str  # fertile, dirty, broken, infertile, discarded, commercial
    quantity: int = Field(default=0, ge=0)
    # `RP-S1-05B`: mismo contrato que en `BirdMovementSchema` — peso promedio finito y `>= 0`.
    avg_weight: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    classification_date: Optional[date] = None
    storage_start_date: Optional[date] = None
    storage_temp_c: Optional[float] = None
    storage_humidity_pct: Optional[float] = None


class FeedMovementSchema(BaseModel):
    """Lectura tolerante (`R-189`/`F-01d`).

    El detalle del evento debe poder leerse aunque existan filas históricas con
    `quantity_kg = 0.0` (creadas por versiones anteriores que enviaban `[{}]` y el
    default no se validaba al registrar). La restricción de escritura vive en
    `FeedMovementCreateSchema`.
    """

    model_config = {"from_attributes": True}
    feed_type_id: Optional[int] = None
    quantity_kg: float = 0.0
    sacks_count: Optional[int] = None
    week_number: Optional[int] = None
    sap_order_id: Optional[str] = None
    # `SPEC 020 §6` · `RR-34`: la fase se deriva del lote en la fecha del evento. Se **lee**,
    # no se escribe; por eso no entra en `FeedMovementCreateSchema`.
    phase_id: Optional[int] = None


class FeedMovementCreateSchema(FeedMovementSchema):
    """Escritura estricta (`R-189`/`F-01d`): una fila sin cantidad (> 0) no es una fila.

    `validate_default=True` es el punto del defecto: con el default sin validar, un
    `{}` del payload se colaba y se persistía como fila vacía.
    """

    quantity_kg: float = Field(default=0.0, gt=0, validate_default=True)
    # `RR-34` · `phase_id` es de solo lectura, pero el esquema de escritura lo hereda del de
    # lectura. Se excluye del volcado para que un valor del cliente no llegue nunca al
    # `INSERT`: la fase la deriva el servidor, no el formulario.
    phase_id: Optional[int] = Field(default=None, exclude=True)


class EggStorageSchema(BaseModel):
    model_config = {"from_attributes": True}
    arrival_date: date
    eggs_received: int = Field(default=0, ge=0)
    storage_temp_c: Optional[float] = None
    storage_humidity_pct: Optional[float] = None
    storage_start_date: Optional[date] = None
    storage_end_date: Optional[date] = None
    transport_temp_c: Optional[float] = None
    transport_duration_min: Optional[int] = None
    lot_id: Optional[int] = None
    notes: Optional[str] = None


class HatcheryParamsSchema(BaseModel):
    model_config = {"from_attributes": True}
    hatchery_id: Optional[int] = None
    incubator_id: Optional[int] = None
    hatcher_id: Optional[int] = None
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    co2: Optional[float] = None
    turning: Optional[bool] = None
    quantity_loaded: Optional[int] = None
    quantity_transferred: Optional[int] = None


class HatcheryParamsCreateSchema(HatcheryParamsSchema):
    """Escritura estricta (`R-189`/`F-01d`): una fila `{}` no es una fila de incubadora."""

    @model_validator(mode="after")
    def _al_menos_un_campo(self):
        if all(v is None for v in self.model_dump().values()):
            raise ValueError("hatchery_params: cada fila debe declarar al menos un campo")
        if any((v or 0) < 0 for v in (self.quantity_loaded, self.quantity_transferred)):
            raise ValueError("hatchery_params: las cantidades no pueden ser negativas")
        return self


class InspectionDetailSchema(BaseModel):
    model_config = {"from_attributes": True}
    house_id: Optional[int] = None  # Scopes record to a specific house; NULL = farm-level
    parameter: str
    value: Optional[str] = None
    value_numeric: Optional[float] = None  # Numeric counterpart for aggregations (T°, H%, etc.)
    status: Optional[str] = None


# ============================================================
# OperationalEvent Schemas
# ============================================================

class OperationalEventBase(BaseModel):
    lot_id: Optional[int] = None
    farm_id: Optional[int] = None
    house_id: Optional[int] = None
    event_type: str
    event_date: date = Field(default_factory=date.today)
    observations: Optional[str] = None
    sap_document_ref: Optional[str] = None
    # Operation-specific catalog references
    supplier_id: Optional[int] = None
    cause_id: Optional[int] = None
    cull_cause_id: Optional[int] = None
    vaccine_id: Optional[int] = None
    vaccination_route: Optional[str] = None
    vaccine_lot_number: Optional[str] = None
    medication_id: Optional[int] = None
    dosage_per_bird: Optional[float] = None
    treatment_days: Optional[int] = None
    destination_farm_id: Optional[int] = None
    destination_plant_id: Optional[int] = None
    #: `DEC-11` · `RR-40`: la **planta incubadora** destino del despacho de huevos. Durante la
    #: transición el despacho que trae su incubadora en `hatchery_params[0].incubator_id` deriva
    #: y guarda esta planta (`destino_del_despacho_de_huevos`).
    destination_hatchery_id: Optional[int] = None
    transport_id: Optional[int] = None
    sample_size: Optional[int] = None
    extra_data: Optional[dict] = None
    #: `GA-REM-021-A` · `B05`: litros del día; obligatorio en `water_consumption`, prohibido en el resto.
    water_liters: Optional[float] = None
    #: `GA-REM-021-B` · `B01`: cuadre de la recepción de reproductoras (`BR-20`); enteros, aves.
    received_total: Optional[int] = Field(default=None, ge=1)
    dead_on_arrival: Optional[int] = Field(default=None, ge=0)
    rejected_on_arrival: Optional[int] = Field(default=None, ge=0)
    #: `GA-REM-021-C` · `B13`: sanos y débiles al nacer (`BR-21`); atributos, no saldo.
    chicks_healthy: Optional[int] = Field(default=None, ge=0)
    chicks_weak: Optional[int] = Field(default=None, ge=0)
    idempotency_key: Optional[str] = None  # Client-generated UUID to prevent duplicate submissions


# Submovimientos: viajan en el mismo cuerpo pero no son columnas del evento.
SUBMOVEMENT_FIELDS: frozenset[str] = frozenset({
    "bird_movements",
    "egg_movements",
    "feed_movements",
    "hatchery_params",
    "inspection_details",
    "egg_storage_records",
})

# Campos que identifican el envío y no pueden cambiar una vez creado el evento:
# alterar el tipo invalidaría las reglas que se le aplicaron al registrarlo, y la clave
# de idempotencia identifica el envío original (BR-12).
IMMUTABLE_AFTER_CREATE: frozenset[str] = frozenset({"event_type", "idempotency_key"})


class OperationalEventCreate(OperationalEventBase):
    bird_movements: list[BirdMovementSchema] = []
    egg_movements: list[EggMovementSchema] = []
    feed_movements: list[FeedMovementCreateSchema] = []
    hatchery_params: list[HatcheryParamsCreateSchema] = []
    inspection_details: list[InspectionDetailSchema] = []
    egg_storage_records: list[EggStorageSchema] = []


class OperationalEventUpdate(BaseModel):
    """Edición del evento antes de enviarlo a revisión.

    Admite los mismos campos operativos que la creación (`R-34`): hasta ahora solo dejaba
    tocar `event_date` y `observations`, de modo que un operador que erraba la vacuna tenía
    que cancelar y volver a registrar, pese a que `docs/12 §3` le reconoce la edición
    mientras el registro no ha salido de sus manos.

    Dos ausencias son deliberadas:

    * **`status`**. El estado solo cambia por las transiciones del flujo. Aceptarlo aquí
      permitía aprobar un evento con un `PUT`, sin revisión, sin segregación y sin dejar
      aprobador (`R-32`).
    * **`event_type` e `idempotency_key`**. Cambiar el tipo invalidaría las reglas que se
      aplicaron al registrar; la clave identifica el envío original (`BR-12`).

    Las restricciones de estado que hacen cumplir `BR-15`, `BR-16` y `RR-01` viven en
    `update_event` y no se relajan: solo se edita en `DRAFT`, `REGISTERED` y `RETURNED`.

    `extra="forbid"` es la diferencia entre rechazar y descartar en silencio: quien envíe
    `status` recibe un 422 explícito, no un 200 que no hizo nada. Es la clase de fallo de
    `P0-13` y `P0-14`, y aquí se cierra por contrato.

    El conjunto de campos se mantiene alineado con `OperationalEventBase` mediante
    `test_p014_persistence.py::test_update_cubre_el_contrato_operativo`.
    """

    model_config = {"extra": "forbid"}

    lot_id: Optional[int] = None
    farm_id: Optional[int] = None
    house_id: Optional[int] = None
    event_date: Optional[date] = None
    observations: Optional[str] = None
    sap_document_ref: Optional[str] = None
    supplier_id: Optional[int] = None
    cause_id: Optional[int] = None
    cull_cause_id: Optional[int] = None
    vaccine_id: Optional[int] = None
    vaccination_route: Optional[str] = None
    vaccine_lot_number: Optional[str] = None
    medication_id: Optional[int] = None
    dosage_per_bird: Optional[float] = None
    treatment_days: Optional[int] = None
    destination_farm_id: Optional[int] = None
    destination_plant_id: Optional[int] = None
    #: `DEC-11`: editable; en la edición solo se verifica la pertenencia de la planta (`BR-07`),
    #: porque `RR-40` y `RR-41` no son retroactivas — como `RR-37`.
    destination_hatchery_id: Optional[int] = None
    transport_id: Optional[int] = None
    sample_size: Optional[int] = None
    extra_data: Optional[dict] = None
    #: `GA-REM-021-A`: editable y **corregible** (`campos_corregibles` deriva de este contrato).
    water_liters: Optional[float] = None
    #: `GA-REM-021-B`: editables por `PUT` (la identidad se revalida); **no** corregibles uno a uno
    #: (`corrections.service.NO_CORREGIBLES_POR_IDENTIDAD`).
    received_total: Optional[int] = Field(default=None, ge=1)
    dead_on_arrival: Optional[int] = Field(default=None, ge=0)
    rejected_on_arrival: Optional[int] = Field(default=None, ge=0)
    #: `GA-REM-021-C`: editables y corregibles uno a uno (la restricción es `≤`, no una igualdad).
    chicks_healthy: Optional[int] = Field(default=None, ge=0)
    chicks_weak: Optional[int] = Field(default=None, ge=0)


class OperationalEventRead(OperationalEventBase):
    id: int
    company_id: int
    status: str
    version: int
    registered_by_id: int
    reviewed_by_id: Optional[int] = None
    approved_by_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    #: Aditivos: se anotan sobre la instancia ORM en el listado/bandeja
    #: (`operations.enrichment.anotar_nombres`). `created_at` es la fecha de registro;
    #: `event_date` la del hecho.
    lot_code: Optional[str] = None
    farm_name: Optional[str] = None
    #: `AC-S1-I01`: la nave del evento, para que el detalle no muestre un id numérico.
    house_name: Optional[str] = None
    #: `HS1-A1` (`GA-UAT-HATCHERY-S1`): el `bird_type` del lote en texto, para que el
    #: consumidor distinga un evento de planta incubadora sin traducir ids.
    lot_bird_type: Optional[str] = None
    #: `DEC-11` · `RR-40`: la **planta incubadora destino** de un despacho de huevos, deducida al
    #: leer (`operations.enrichment.anotar_nombres`, con el único helper
    #: `destino_del_despacho_de_huevos`): la columna si la declara y, si no, la planta de la
    #: incubadora que el formato transitorio guardó en `hatchery_params[0].incubator_id`. No se
    #: persiste ni reescribe ningún registro histórico.
    planta_destino: Optional[int] = None
    planta_destino_nombre: Optional[str] = None
    registered_by_name: Optional[str] = None
    model_config = {"from_attributes": True}


class EvidenceRead(BaseModel):
    id: int
    event_id: int
    file_name: str
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    evidence_type: str
    description: Optional[str] = None
    uploaded_by_id: int
    created_at: datetime
    model_config = {"from_attributes": True}


class OperationalAlertRead(BaseModel):
    id: int
    company_id: int
    lot_id: int
    event_id: Optional[int] = None
    alert_type: str
    severity: str
    message: str
    threshold_value: Optional[float] = None
    actual_value: Optional[float] = None
    is_resolved: bool
    resolved_at: Optional[datetime] = None
    created_at: datetime
    model_config = {"from_attributes": True}


class OperationalEventDetailRead(OperationalEventRead):
    bird_movements: list[BirdMovementSchema] = []
    egg_movements: list[EggMovementSchema] = []
    feed_movements: list[FeedMovementSchema] = []
    hatchery_params: list[HatcheryParamsSchema] = []
    inspection_details: list[InspectionDetailSchema] = []
    egg_storage_records: list[EggStorageSchema] = []
    evidences: list[EvidenceRead] = []


# ============================================================
# List of all event types for documentation/reference
# ============================================================

ALL_EVENT_TYPES = [
    {"type": "bird_reception", "label": "Recepción de Aves"},
    {"type": "bird_distribution", "label": "Distribución de Aves"},
    {"type": "bird_transfer", "label": "Transferencia de Aves"},
    {"type": "bird_exit", "label": "Salida de Aves"},
    {"type": "feed_registration", "label": "Registro de Alimento"},
    {"type": "weight_recording", "label": "Registro de Pesaje"},
    {"type": "mortality_recording", "label": "Registro de Mortalidad"},
    {"type": "cull_recording", "label": "Registro de Descarte"},
    {"type": "vaccination", "label": "Vacunación"},
    {"type": "medication", "label": "Medicación"},
    # `R-220` · A14 (B-24): el tipo informativo existe y el cliente debe poder rotularlo.
    {"type": "water_consumption", "label": "Consumo de Agua"},
    {"type": "farm_inspection", "label": "Inspección de Granja"},
    {"type": "transport_inspection", "label": "Inspección de Transporte"},
    {"type": "hatchery_inspection", "label": "Inspección de Incubadora"},
    {"type": "egg_collection", "label": "Recolección de Huevos"},
    {"type": "egg_classification", "label": "Clasificación de Huevos"},
    {"type": "egg_reception_classification", "label": "Clasificación de Huevos Recibidos (Incubadora)"},
    {"type": "egg_dispatch", "label": "Despacho de Huevos"},
    {"type": "egg_reception_hatchery", "label": "Recepción de Huevos (Incubadora)"},
    {"type": "incubation_load", "label": "Carga de Incubación"},
    {"type": "ovoscopy", "label": "Ovoscopia"},
    {"type": "transfer_to_hatcher", "label": "Transferencia a Nacedora"},
    {"type": "birth_registration", "label": "Registro de Nacimiento"},
    {"type": "chick_dispatch", "label": "Despacho de Pollitos"},
    {"type": "lot_closure", "label": "Cierre de Lote"},
    {"type": "grandparent_import", "label": "Importación de Abuelas"},
]


# ============================================================
# Evaluación de peso contra la curva estándar · `GA-REM-037` enmienda A · `R-97`
# ============================================================

class WeightEvaluationRow(BaseModel):
    """Un peso juzgado contra el rango que le corresponde por edad."""
    avg_weight: float
    #: `below_standard` · `within_standard` · `above_standard` · `no_reference`
    status: str
    #: `None` cuando no hay referencia. **No** es cero: cero sería un rango de verdad.
    expected_min: Optional[float] = None
    expected_target: Optional[float] = None
    expected_max: Optional[float] = None


class WeightEvaluationRead(BaseModel):
    """Lo que el motor de curva concluyó sobre los pesos de un evento.

    `AC26`. Existe porque el cálculo no era observable: su único consumidor emitía alerta
    solo al salirse del rango, de modo que «dentro de norma» y «sin referencia» eran
    indistinguibles desde fuera. `reason` nombra por qué falta la referencia cuando falta.
    """
    event_id: int
    lot_id: Optional[int] = None
    age_days: Optional[int] = None
    curve_version_label: Optional[str] = None
    reason: Optional[str] = None
    evaluations: list[WeightEvaluationRow] = []


class ClassificationRequest(BaseModel):
    """`GA-REM-040` fase 6. La cadena se elige por su **habilitación de empresa**.

    No por el catálogo global: así el destino queda atado a una empresa concreta y la
    combinación entre empresas no se puede ni escribir — el mismo criterio de `OD-09.d`.

    `SPEC 016` · `O-3`: la unidad se puede nombrar **por su código** (`business_unit_code`)
    además de por el identificador de la habilitación. El código es lo que la pantalla de la
    bandeja conoce —sale de `classification-candidates`—, y la empresa con la que se resuelve
    es siempre la **del evento**, nunca una que venga en el cuerpo: aceptar un `company_id`
    del cliente sería la forma más directa de clasificar el registro del vecino. Exactamente
    uno de los dos campos, para que no haya dos respuestas a la misma pregunta.

    Y el **motivo es obligatorio**, igual que en la corrección: dejar constancia de que
    alguien decidió la cadena sin decir por qué convierte la trazabilidad en un sello.
    """

    model_config = {"extra": "forbid"}

    #: La habilitación por su fila. `None` cuando se nombra por código.
    company_business_unit_id: Optional[int] = None
    #: El código de la unidad (`hatchery`, `breeder`…). `None` cuando se usa el id.
    business_unit_code: Optional[str] = None
    #: Por qué se atribuye a esa cadena. Obligatorio: sin él no hay trazabilidad.
    reason: str

    @field_validator("reason")
    @classmethod
    def _motivo_declarado(cls, v: str) -> str:
        texto = v.strip()
        if len(texto) < 3:
            raise ValueError("el motivo debe tener al menos 3 caracteres")
        if len(texto) > 500:
            raise ValueError("el motivo no puede superar los 500 caracteres")
        return texto

    @model_validator(mode="after")
    def _exactamente_una_unidad(self) -> "ClassificationRequest":
        por_id = self.company_business_unit_id is not None
        por_codigo = bool(self.business_unit_code)
        if por_id == por_codigo:
            raise ValueError("indique la unidad por su codigo (business_unit_code)")
        return self


class ClassificationCandidateRead(BaseModel):
    """Una cadena a la que se puede clasificar un pendiente — `SPEC 016` · `O-3`.

    Solo `code` y `name_key`: lo mínimo para pintar el desplegable. **Sin el `id` de la
    habilitación** — el mismo criterio de `HabilitacionRead` (`AC-F03`): exponerlo invita a
    aceptarlo como entrada, que es por donde se cuela una habilitación de otro inquilino.
    """

    code: str
    name_key: str


class ReclassificationRequest(BaseModel):
    """`OD-10.d`. Corregir una atribución exige decir **por qué**.

    Un motivo vacío convierte la trazabilidad en un sello: quedaría constancia de que alguien
    cambió la cadena y ninguna de la razón, que es justo lo que hará falta el día que se
    revise.
    """

    model_config = {"extra": "forbid"}

    company_business_unit_id: int
    reason: str = Field(..., min_length=1)

    @field_validator("reason")
    @classmethod
    def _no_en_blanco(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("el motivo no puede estar en blanco")
        return v.strip()
