"""Cuestionario de gustos: tipos fijos de preferencia, con "grupo" en lugar de "tamaño" (ADR-0009).

Revision ID: 0002
Revises: 0001
Fecha: 2026-11-25
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOMBRE = "ck_preferencias_usuario_tipo_preferencia"


def upgrade() -> None:
    # Si hubiera respuestas de "tamaño" (cuestionario anterior), se descartan: ya no se preguntan.
    op.execute("DELETE FROM preferencias_usuario WHERE tipo IN ('tamano', 'tamaño')")
    op.create_check_constraint(
        op.f(NOMBRE),
        "preferencias_usuario",
        "tipo IN ('dieta', 'periodo', 'grupo', 'region')",
    )


def downgrade() -> None:
    op.drop_constraint(op.f(NOMBRE), "preferencias_usuario", type_="check")
