"""Especie tipo, especies válidas y texto de búsqueda por especie (ADR-0013).

Permite que "rex", "t rex" o "tyrannosaurus rex" encuentren a Tyrannosaurus.

Revision ID: 0005
Revises: 0004
Fecha: 2026-11-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("dinosaurios", sa.Column("especie_tipo", sa.String(length=200), nullable=True))
    op.add_column(
        "dinosaurios",
        sa.Column(
            "especies",
            postgresql.ARRAY(sa.String(length=200)),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
    )
    op.add_column("dinosaurios", sa.Column("texto_busqueda", sa.Text(), nullable=True))
    op.execute(
        "CREATE INDEX ix_dinosaurios_texto_busqueda_trgm ON dinosaurios "
        "USING gin (public.normalizar_nombre(texto_busqueda) gin_trgm_ops)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_dinosaurios_texto_busqueda_trgm")
    op.drop_column("dinosaurios", "texto_busqueda")
    op.drop_column("dinosaurios", "especies")
    op.drop_column("dinosaurios", "especie_tipo")
