"""
Generic CRUD service for master data entities.
Multi-company aware: auto-filters by company_id for non-super-admin users.
"""
from typing import Any, Optional, Type

from fastapi import HTTPException, status
from sqlalchemy import false as sa_false, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import Base
from ..audit.models import AuditAction
from ..operations.validators import BusinessRuleViolation
from .models import Farm, Hatchery


def _serializable(valor: Any) -> Any:
    """Lo que cabe en una columna JSON; el resto se guarda por su representación."""
    if valor is None or isinstance(valor, (str, int, float, bool)):
        return valor
    return str(valor)


def _limpio(datos: dict | None) -> dict | None:
    return {k: _serializable(v) for k, v in datos.items()} if datos else None


class MasterService:
    """Generic CRUD service for any SQLAlchemy model, with multi-company support."""

    def __init__(
        self,
        db: AsyncSession,
        model: Type[Base],
        current_user: Optional[dict[str, Any]] = None,
        unidades: Optional[list[str]] = None,
    ):
        self.db = db
        self.model = model
        self.current_user = current_user or {}
        self.is_super_admin = self.current_user.get("is_super_admin", False)
        self.user_company_id = self.current_user.get("company_id")
        #: Unidades de negocio efectivas del usuario (`GA-REM-040` fase 3). `None` significa
        #: «esta llamada no acota por unidad»; una lista vacía significa «ninguna», que es
        #: distinto y da cero filas. Lo resuelve quien construye el servicio, porque
        #: resolverlo es una consulta y este constructor es síncrono.
        self.unidades = unidades

    #: Modelos cuya clave de inquilino es su **propia clave primaria** — `R-115`.
    #:
    #: `Company` no tiene ni puede tener `company_id`: la empresa **es** el inquilino. El
    #: filtro genérico preguntaba `hasattr(modelo, "company_id")`, que para ella es falso, y
    #: por tanto no acotaba nunca: cualquier usuario con `masters:read` listaba todas las
    #: empresas del sistema. Se declara aquí, por nombre de tabla, en vez de deducirse: una
    #: excepción declarada se puede revisar; una deducida se olvida.
    _INQUILINO_POR_IDENTIDAD = {"companies"}

    #: Superficies de **control global** — `OD-14.a`. La autoridad global las ve enteras,
    #: sin depender de la empresa seleccionada. Es una lista corta y declarada a propósito:
    #: lo que no está aquí es de inquilino, incluso para el Super Administrador, y por tanto
    #: exige contexto. No hay clase por omisión.
    _CONTROL_GLOBAL = {"companies"}

    #: Catálogos con valores de plataforma: `company_id NULL` = compartido, solo lectura para
    #: la empresa.
    #:
    #: Se declaran por nombre de tabla, como las otras dos listas, en vez de deducirse de
    #: `company_id` anulable: la anulabilidad dice que el esquema lo permite, no que este
    #: catálogo lo use. El patrón de `verificar_catalogo_de_empresa` (`app/tenancy.py`) ya
    #: trata `NULL` como compartido al **referenciar**; esto es lo mismo al **listar**, y sin
    #: el listado la fila compartida sería inalcanzable aunque la validación la admitiera.
    _CATALOGOS_CON_COMPARTIDOS = {"mortality_causes", "cull_causes"}

    #: Catálogos **globales de plataforma**: no declaran `company_id` y los comparten todas
    #: las empresas, así que escribirlos desde un rol de inquilino cambia lo que ven las
    #: demás — `SEC-04-01` · C-1. Se declaran por nombre de tabla, como las otras listas:
    #: que el esquema no tenga `company_id` dice que la fila no es de nadie, no que
    #: cualquiera pueda administrarla.
    #:
    #: La **lectura no cambia**: que ambas empresas vean la raza y la fase globales es el
    #: diseño del catálogo (`TENANT_RESOURCE_CLASSIFICATION.md`). Lo que se reserva a la
    #: autoridad global (`is_super_admin`) es el alta, la renombrada y la baja. No entran
    #: aquí `mortality_causes` ni `cull_causes`: tienen su propio régimen compartido
    #: (`_CATALOGOS_CON_COMPARTIDOS`) y no se toca.
    _CATALOGOS_SOLO_AUTORIDAD_GLOBAL = {"breeds", "productive_phases"}

    #: Modelos cuya empresa **no** está en la fila sino en su padre — `GA-UAT-BREEDER` · S2.
    #:
    #: Ni las máquinas de planta (`incubators`, `hatchers`) ni los galpones (`houses`)
    #: declaran `company_id`: las primeras son de la empresa de su `hatchery`
    #: (`hatchery_id` → `Hatchery.company_id`) y los segundos de la de su `farm`
    #: (`farm_id` → `Farm.company_id`). Sin declararlo, el filtro genérico no encontraba
    #: `company_id` y el listado —y el detalle, la edición y la baja— alcanzaba máquinas y
    #: galpones de otra empresa. Se declara por nombre de tabla, como las otras listas, y se
    #: acota con una subconsulta y no con una unión: el recuento y la paginación siguen
    #: contando máquinas y galpones, no plantas ni granjas.
    _INQUILINO_POR_PADRE = {
        "incubators": ("hatchery_id", Hatchery),
        "hatchers": ("hatchery_id", Hatchery),
        "houses": ("farm_id", Farm),
    }

    def _apply_company_filter(self, query, incluir_compartidos: bool = False):
        """Acota la consulta al inquilino del actor. `RQ-03` · `AC05`.

        Cuatro casos y ninguno implícito:

        ```
        CONTROL GLOBAL       sin filtro, **solo** para la autoridad global y **solo** sobre
                             las superficies declaradas en `_CONTROL_GLOBAL` — `OD-14.c`.
        SIN EMPRESA          cero filas, autoridad global incluida. `OD-14.d`: sin contexto
                             no se obtiene la unión de inquilinos.
        CON EMPRESA          por `company_id`, por `id` si el modelo **es** el inquilino, o
                             por su padre —planta o granja— si cuelga de él
                             (`_INQUILINO_POR_PADRE`).
        CATÁLOGO COMPARTIDO  en lectura, y solo en los catálogos de
                             `_CATALOGOS_CON_COMPARTIDOS`, además de las filas propias salen
                             las de `company_id NULL` — `SPEC 020 §6` · `RR-32`.
        ```

        El caso de en medio era `fail-open` —`R-116`—: `if not self.user_company_id: return
        query` devolvía la consulta **sin acotar**, y el comentario original admitía que la
        intención no se había resuelto («return empty or filter by id»). Un actor sin empresa
        efectiva veía los maestros de todas. `GA-REM-040` había resuelto el mismo dilema al
        revés para las unidades: sin concesiones, ninguna unidad, nunca «toda la empresa».

        El cuarto caso es **solo de lectura y explícito** (`incluir_compartidos`): el detalle,
        la actualización y la baja lo llaman sin el parámetro, de modo que la fila compartida
        sigue siendo invisible para ellos y acaban en 404. Una fila de plataforma se lista
        junto a las propias; no se edita ni se da de baja desde un inquilino.

        Los catálogos de plataforma sin `company_id` —fases productivas y similares— quedan
        fuera a propósito: su diseño admite el uso compartido, y así consta en
        `TENANT_RESOURCE_CLASSIFICATION.md`.
        """
        if self.is_super_admin and self.model.__tablename__ in self._CONTROL_GLOBAL:
            # `OD-14.c`: el catálogo de empresas es control global. `docs/02 §3.1.4` sigue
            # cumpliéndose aquí, que es donde la frase tenía sentido.
            return query
        if self.user_company_id is None:
            # Nunca «sin empresa, todas las empresas». Cero filas, y el detalle por
            # identificador acaba en 404 por la misma vía.
            return query.where(sa_false())
        if self.model.__tablename__ in self._INQUILINO_POR_IDENTIDAD:
            return query.where(self.model.id == self.user_company_id)
        if hasattr(self.model, "company_id"):
            if incluir_compartidos and self.model.__tablename__ in self._CATALOGOS_CON_COMPARTIDOS:
                # La compartida (`company_id NULL`) es de plataforma: se lee, no se toca.
                return query.where(or_(
                    self.model.company_id == self.user_company_id,
                    self.model.company_id.is_(None),
                ))
            query = query.where(self.model.company_id == self.user_company_id)
        elif self.model.__tablename__ in self._INQUILINO_POR_PADRE:
            # `GA-UAT-BREEDER` · S2. La máquina es de la empresa de su planta y el galpón de
            # la de su granja; el de otra empresa queda fuera de la consulta, así que el
            # detalle por identificador acaba en 404 por la misma vía que cualquier otra
            # fila ajena.
            campo, padre = self._INQUILINO_POR_PADRE[self.model.__tablename__]
            query = query.where(getattr(self.model, campo).in_(
                select(padre.id).where(padre.company_id == self.user_company_id)
            ))
        return query

    def _apply_business_unit_filter(self, query):
        """Acota por unidad de negocio. `GA-REM-040 AC-C08` / `T-040-09`.

        Vive junto al filtro de empresa y **se aplica donde se aplica aquél**: si el de
        empresa no actúa —Super Administrador, o modelo sin `company_id`—, éste tampoco.
        Separarlos daría dos alcances distintos en la misma consulta y nadie sabría cuál
        manda.

        El Super Administrador **ya no queda fuera** (`GA-FE-02-D` · `OD-16`, ratificado por
        el propietario): la habilitación de la empresa es absoluta para el dato productivo
        también para la autoridad global, así que el predicado se aplica con **su** alcance
        —las unidades habilitadas de la empresa, resueltas por
        `unidades_de_alcance_productivo`—. La excepción de la fase 3 («certificada en
        `GA-REM-002`») queda superada en LECTURAS productivas: una certificación anterior no
        anula una decisión posterior del propietario.
        """
        from ..business_units.scope import predicado

        if self.unidades is None:
            return query
        condicion = predicado(self.model, self.unidades)
        return query if condicion is None else query.where(condicion)

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 20,
        search: str = "",
        search_fields: Optional[list[str]] = None,
        filters: Optional[dict[str, Any]] = None,
        order_by: str = "id",
    ) -> tuple[list[Any], int]:
        """Get paginated list with search, filters, and company isolation."""
        query = select(self.model)

        # Company isolation
        # `incluir_compartidos=True`: el **listado** de los catálogos de
        # `_CATALOGOS_CON_COMPARTIDOS` muestra también las filas de plataforma. El detalle y
        # las escrituras no, porque no pasan el parámetro (`SPEC 020 §6` · `RR-32`).
        query = self._apply_company_filter(query, incluir_compartidos=True)
        # Unidad de negocio. Antes del recuento y de la paginación: si fuera después, el
        # total contaría filas ocultas —revelándolas por diferencia— y la primera página
        # llegaría con huecos donde estaban las ajenas.
        query = self._apply_business_unit_filter(query)

        # Text search
        if search and search_fields:
            search_conditions = []
            for field in search_fields:
                col = getattr(self.model, field, None)
                if col is not None:
                    search_conditions.append(col.ilike(f"%{search}%"))
            if search_conditions:
                query = query.where(or_(*search_conditions))

        # Extra filters
        if filters:
            for key, value in filters.items():
                col = getattr(self.model, key, None)
                if col is not None and value is not None:
                    query = query.where(col == value)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0

        # Order, paginate
        order_col = getattr(self.model, order_by, self.model.id)
        query = query.order_by(order_col).offset(skip).limit(limit)
        result = await self.db.execute(query)
        items = result.scalars().all()

        return items, total

    async def get_by_id(self, item_id: int) -> Any:
        """Get single item by ID, respecting company isolation.

        Sin `incluir_compartidos`: la fila compartida (`company_id NULL`) se lista pero no se
        abre por identificador, así que `update` y `deactivate` —que pasan por aquí— no pueden
        tocarla desde una empresa (`SPEC 020 §6` · `RR-32`).
        """
        query = self._apply_company_filter(select(self.model))
        query = self._apply_business_unit_filter(query)
        query = query.where(self.model.id == item_id)
        result = await self.db.execute(query)
        item = result.scalar_one_or_none()
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"{self.model.__name__} no encontrado",
            )
        return item

    #: Claves foráneas estructurales de los maestros: definen de quién es el dato.
    #: Los catálogos con `company_id` anulable quedan fuera a proposito — su diseño
    #: admite el uso compartido entre empresas.
    _PADRES_TENANT = {"farm_id": "Farm", "hatchery_id": "Hatchery"}

    #: Modelos que pueden referenciar una **línea genética** desde el CRUD genérico —
    #: `SEC-04-01` · C-2. Vive aparte de `_PADRES_TENANT` porque la línea es un catálogo
    #: con `company_id` **anulable** y su contrato no es el de pertenencia estricta sino el
    #: de `verificar_catalogo_de_empresa` (`R-179`): la de plataforma (`company_id NULL`) se
    #: admite, la propia se admite, la ajena se comporta como inexistente.
    #:
    #: `lots` queda fuera a propósito: su pertenencia ya se valida en `lots/service.py`
    #: (`R-203`) con la semántica de «referencia nueva» de `OD-21`, que aquí se perdería.
    _MODELOS_CON_LINEA_GENETICA = {"breeds"}

    def _exigir_autoridad_global(self) -> None:
        """`SEC-04-01` · C-1: un catálogo de plataforma lo escribe solo la autoridad global.

        Se comprueba **antes** de resolver la fila. Al inquilino no se le responde `404` por
        un catálogo que sí ve —es global, y por eso lo lista— sino `403`: la fila existe y
        es legible; lo que falta es la autoridad para cambiarla.
        """
        if (self.model.__tablename__ in self._CATALOGOS_SOLO_AUTORIDAD_GLOBAL
                and not self.is_super_admin):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Este catálogo es global: solo la autoridad global puede modificarlo",
            )

    async def _verificar_padres(self, item_data: dict) -> None:
        """El recurso padre debe pertenecer a la misma compañía (`GA-REM-002 AC10`).

        Sin esto, un galpón podía crearse bajo la granja de otra empresa: el hijo quedaba
        asignado a una compañía y colgando de la estructura de otra. Es la misma clase de
        defecto que `R-42`, en el árbol de maestros (`R-59`).
        """
        from ..tenancy import verificar_pertenencia
        from . import models as masters_models

        for campo, nombre_modelo in self._PADRES_TENANT.items():
            valor = item_data.get(campo)
            if valor is None:
                continue
            await verificar_pertenencia(
                self.db, getattr(masters_models, nombre_modelo), valor,
                self.user_company_id, nombre_modelo,
            )

        if self.model.__tablename__ in self._MODELOS_CON_LINEA_GENETICA:
            await self._verificar_linea_genetica(item_data.get("genetic_line_id"))

    async def _verificar_linea_genetica(self, valor: Any) -> None:
        """`SEC-04-01` · C-2: la línea genética referenciada debe ser visible para el actor.

        `verificar_catalogo_de_empresa` (`R-179`) admite la línea compartida —`company_id`
        nulo— y la de la propia empresa; la de otra se comporta como inexistente (`BR-07`,
        `400`), sin distinguir «no existe» de «no es tuya».

        La autoridad global **sin empresa efectiva** no abre la mano por serlo: `OD-14.d`
        prohíbe «sin empresa → todas las empresas», así que solo puede referenciar la línea
        de plataforma. Situarse en una empresa (`switch-company`, `OD-14.b`) le da el
        alcance normal.
        """
        if valor is None:
            return
        from ..tenancy import verificar_catalogo_de_empresa
        from .models import GeneticLine

        if self.is_super_admin and self.user_company_id is None:
            duenio = (await self.db.execute(
                select(GeneticLine.company_id).where(GeneticLine.id == valor)
            )).one_or_none()
            if duenio is None or duenio[0] is not None:
                raise BusinessRuleViolation("Línea genética no encontrado", "BR-07")
            return
        await verificar_catalogo_de_empresa(
            self.db, GeneticLine, valor, self.user_company_id, "Línea genética",
        )

    async def _auditar(self, accion, item, previos=None, nuevos=None) -> None:
        """`GA-REM-032 AC02`. Alta, edición y baja lógica de un maestro o un lote.

        Los listeners solo vigilan el ciclo del evento operativo, de modo que crear una
        granja o editar un lote no dejaba rastro alguno. Vive aquí, en el servicio común de
        los maestros, y no repartido por diecinueve routers.
        """
        from ..audit.helpers import audit_accion
        from ..audit.models import AuditModule
        from .models import Lot

        await audit_accion(
            self.db, usuario=self.current_user, accion=accion,
            modulo=AuditModule.LOTS if self.model is Lot else AuditModule.MASTERS,
            entity_type=self.model.__name__.lower(), entity_id=item.id,
            company_id=getattr(item, "company_id", None) or self.user_company_id,
            previous_values=_limpio(previos), new_values=_limpio(nuevos),
        )

    async def create(self, data: Any) -> Any:
        """Create a new item. Auto-assigns company_id from current user."""
        # `SEC-04-01` · C-1. Antes de todo lo demás: un catálogo de plataforma no se crea
        # desde un inquilino.
        self._exigir_autoridad_global()

        item_data = data.model_dump()

        # `R-196`/`R-50`. La empresa de un maestro con `company_id` la resuelve
        # el servidor desde el contexto del actor: un valor del cliente nunca
        # se impone (ni siquiera el de otra empresa), y sin contexto la
        # creación falla cerrada.
        if hasattr(self.model, "company_id"):
            if self.user_company_id:
                item_data["company_id"] = self.user_company_id
            elif item_data.get("company_id") is None:
                raise BusinessRuleViolation("No hay empresa efectiva", "BR-07")

        await self._verificar_padres(item_data)

        item = self.model(**item_data)
        self.db.add(item)
        await self.db.flush()
        await self.db.refresh(item)
        await self._auditar(AuditAction.CREATED, item, nuevos=item_data)
        return item

    async def update(self, item_id: int, data: Any) -> Any:
        """Update an existing item. Respects company isolation."""
        # `SEC-04-01` · C-1. Antes de `get_by_id`: al inquilino le corresponde `403`, no el
        # `404` de una fila que sí puede leer.
        self._exigir_autoridad_global()
        item = await self.get_by_id(item_id)
        update_data = data.model_dump(exclude_unset=True)
        # Mover un maestro bajo un padre ajeno es la misma escritura entre inquilinos que
        # crearlo ahi (`R-59`).
        await self._verificar_padres(update_data)
        previos = {k: _serializable(getattr(item, k, None)) for k in update_data}
        for key, value in update_data.items():
            setattr(item, key, value)
        await self.db.flush()
        await self.db.refresh(item)
        await self._auditar(AuditAction.UPDATED, item,
                            previos=previos, nuevos=update_data)
        return item

    async def deactivate(self, item_id: int) -> None:
        """Soft delete: set is_active=False. Respects company isolation."""
        # `SEC-04-01` · C-1. Mismo orden que en `update`: `403` antes que `404`.
        self._exigir_autoridad_global()
        item = await self.get_by_id(item_id)
        item.is_active = False
        await self.db.flush()
        await self._auditar(AuditAction.DELETED, item)
