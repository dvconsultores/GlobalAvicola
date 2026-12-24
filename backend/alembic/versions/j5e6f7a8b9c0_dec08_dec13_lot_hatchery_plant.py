"""planta incubadora como ubicación operativa del lote — `DEC-08` · `DEC-13` · `RR-39`

La propietaria ratificó que la **planta incubadora** (`hatcheries`) es la ubicación
operativa de un lote de incubadora, y no una granja ni un galpón. La decisión tiene dos
consecuencias y esta migración es solo la primera:

1. `lots.hatchery_id` — columna **opcional** (`Integer`, nula). Un lote de incubadora puede
   declarar la planta donde opera; los lotes que no la declaran siguen siendo legibles y no
   se inventa granja ni planta ficticia para rellenarlos. La regla de dominio que la
   acompaña (`RR-39`: solo un lote de incubadora puede llevar planta) vive en
   `app/lots/service.py`, no aquí.
2. Nada más. El conflicto entre la planta del evento y la del lote (`RR-38`) es otro paso y
   tiene su propia migración, si la necesita.

**Relleno de datos.** Se copia la planta **solo** cuando la fuente es inequívoca: lotes que
tienen fila(s) en `hatchery_openings` (la apertura de un proceso de incubación en curso,
`SPEC 006`) y en las que **todas** apuntan a la misma planta. Si un lote tuviera aperturas
en más de una planta, el dato no dice cuál es la del lote —el histórico no se reescribe con
una suposición— y la columna queda nula, que es el estado honesto. Los demás lotes quedan
nulos a propósito: la planta no se deduce de la granja ni del galpón, y no hay granjas
ficticias (`DEC-08`).

`downgrade()` retira índice y columna. La columna es aditiva y nula: no se pierde ningún
dato que no estuviera ya en `hatchery_openings` o en la declaración del lote.

Revision ID: j5e6f7a8b9c0
Revises: i4d5e6f7a8b9
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "j5e6f7a8b9c0"
down_revision = "i4d5e6f7a8b9"
branch_labels = None
depends_on = None

#: Nombre del índice y de la clave foránea. Constantes para que `downgrade()` retirase lo
#: mismo que creó `upgrade()` aunque el nombre cambie en un solo sitio.
NOMBRE_INDICE = "ix_lots_hatchery_id"
NOMBRE_FK = "fk_lots_hatchery_id"

#: Relleno desde las aperturas de incubadora. Una sola sentencia, portable (PostgreSQL y
#: SQLite): el `UPDATE` correlacionado no depende de `UPDATE … FROM`.
#:
#: - `lots.hatchery_id IS NULL`: no se pisa una planta ya declarada.
#: - `COUNT(DISTINCT …) = 1`: solo cuando **todas** las aperturas del lote apuntan a la misma
#:   planta. Sin aperturas el recuento es `0` y el lote queda fuera; con dos plantas distintas
#:   es `2` y también queda fuera (no se adivina).
_SQL_RELLENO = (
    "UPDATE lots "
    "SET hatchery_id = ("
    "  SELECT ho.hatchery_id FROM hatchery_openings ho WHERE ho.lot_id = lots.id"
    ") "
    "WHERE lots.hatchery_id IS NULL "
    "AND ("
    "  SELECT COUNT(DISTINCT ho.hatchery_id) FROM hatchery_openings ho "
    "  WHERE ho.lot_id = lots.id"
    ") = 1"
)


def rellenar_planta_desde_aperturas(conexion: sa.Connection) -> int:
    """Copia la planta única de las aperturas de incubadora a `lots.hatchery_id`.

    Devuelve cuántos lotes se rellenaron. Expuesta con nombre propio —y no en línea dentro
    de `upgrade`— para que la prueba pueda ejecutarla sobre datos conocidos sin inventarse
    una segunda copia del SQL.
    """
    return conexion.execute(sa.text(_SQL_RELLENO)).rowcount


def upgrade() -> None:
    op.add_column("lots", sa.Column("hatchery_id", sa.Integer(), nullable=True))
    op.create_foreign_key(NOMBRE_FK, "lots", "hatcheries", ["hatchery_id"], ["id"])
    op.create_index(NOMBRE_INDICE, "lots", ["hatchery_id"])

    rellenados = rellenar_planta_desde_aperturas(op.get_bind())
    print(f"[DEC-08/DEC-13] lotes con planta copiada de su apertura: {rellenados}")


def downgrade() -> None:
    op.drop_index(NOMBRE_INDICE, table_name="lots")
    op.drop_constraint(NOMBRE_FK, "lots", type_="foreignkey")
    op.drop_column("lots", "hatchery_id")
