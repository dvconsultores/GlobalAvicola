"""destino del despacho de huevos como planta incubadora — `DEC-11` · `DEC-10` · `RR-40` · `RR-41`

El propietario ratificó que el destino de un **despacho de huevos** (`egg_dispatch`) es una
**planta incubadora** (`hatcheries`), no una máquina. Hasta hoy el formulario la guardaba como
el id de una **incubadora** en `hatchery_params[0].incubator_id`, que es la máquina *de* la
planta y no la planta.

Esta migración es solo la columna que faltaba:

1. `operational_events.destination_hatchery_id` — `Integer` **opcional** (nula), con clave foránea
   a `hatcheries.id` e índice. Convive con `destination_farm_id` (otro destino posible) y con
   `destination_plant_id`, que **no** se toca: esa apunta a `processing_plants`, que es la planta
   de beneficio y otra cosa.

**Sin relleno.** Ninguna fila histórica se modifica: los despachos que guardaron una máquina se
siguen leyendo **deduciendo** la planta de esa máquina (`app/operations/validators.py::
destino_del_despacho_de_huevos`), sin transformarlos en masa y sin casar nada por nombre. La
columna queda nula en todo el histórico, que es el estado honesto: no se inventa un destino que
el registro no declaró.

`downgrade()` retira índice, clave foránea y columna, y **se detiene** si la columna tiene algún
valor: borrarla sería perder el destino que los despachos nuevos sí declararon, y una marcha
atrás no puede decidir eso en silencio.

Revision ID: k6f7a8b9c0d1
Revises: j5e6f7a8b9c0
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "k6f7a8b9c0d1"
down_revision = "j5e6f7a8b9c0"
branch_labels = None
depends_on = None

#: Nombre del índice y de la clave foránea. Constantes para que `downgrade()` retire lo mismo
#: que creó `upgrade()` aunque el nombre cambie en un solo sitio.
NOMBRE_INDICE = "ix_operational_events_destination_hatchery_id"
NOMBRE_FK = "fk_operational_events_destination_hatchery_id"


def upgrade() -> None:
    op.add_column(
        "operational_events",
        sa.Column("destination_hatchery_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        NOMBRE_FK, "operational_events", "hatcheries", ["destination_hatchery_id"], ["id"],
    )
    op.create_index(NOMBRE_INDICE, "operational_events", ["destination_hatchery_id"])


def downgrade() -> None:
    con_destino = op.get_bind().execute(
        sa.text(
            "SELECT count(*) FROM operational_events "
            "WHERE destination_hatchery_id IS NOT NULL"
        )
    ).scalar()
    if con_destino:
        raise RuntimeError(
            f"{con_destino} eventos declaran su planta incubadora destino "
            "(`operational_events.destination_hatchery_id`). Borrar la columna perdería ese "
            "dato: no se elimina en silencio. Resuélvase a mano y reintente."
        )
    op.drop_index(NOMBRE_INDICE, table_name="operational_events")
    op.drop_constraint(NOMBRE_FK, "operational_events", type_="foreignkey")
    op.drop_column("operational_events", "destination_hatchery_id")
