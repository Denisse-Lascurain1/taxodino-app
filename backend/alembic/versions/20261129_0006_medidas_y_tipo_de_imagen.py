"""Medidas, tipo y miniatura grande de las imágenes (ADR-0019).

La app muestra cada imagen completa (sin recortar) y elige su alto según la proporción; el crédito
indica «Fósil», «Ilustración» o «Diagrama» cuando las categorías de Commons lo dicen.

Revision ID: 0006
Revises: 0005
Fecha: 2026-11-29
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("imagenes", sa.Column("miniatura_grande", sa.Text(), nullable=True))
    op.add_column("imagenes", sa.Column("ancho", sa.Integer(), nullable=True))
    op.add_column("imagenes", sa.Column("alto", sa.Integer(), nullable=True))
    op.add_column("imagenes", sa.Column("tipo", sa.String(length=20), nullable=True))
    op.create_check_constraint(
        op.f("ck_imagenes_tipo_valido"),
        "imagenes",
        "tipo IS NULL OR tipo IN ('fosil', 'ilustracion', 'diagrama', 'modelo', 'mapa')",
    )
    op.create_check_constraint(
        op.f("ck_imagenes_medidas_positivas"),
        "imagenes",
        "(ancho IS NULL OR ancho > 0) AND (alto IS NULL OR alto > 0)",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_imagenes_medidas_positivas"), "imagenes", type_="check")
    op.drop_constraint(op.f("ck_imagenes_tipo_valido"), "imagenes", type_="check")
    op.drop_column("imagenes", "tipo")
    op.drop_column("imagenes", "alto")
    op.drop_column("imagenes", "ancho")
    op.drop_column("imagenes", "miniatura_grande")
