"""Búsqueda difusa normalizada (ADR-0013).

`normalizar_nombre(texto)`: sin acentos, en minúsculas, y→i y sin letras repetidas seguidas, de modo
que "tiranosaurus" y "Tyrannosaurus" quedan iguales. Índice trigram sobre esa expresión.

Revision ID: 0004
Revises: 0003
Fecha: 2026-11-25
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS unaccent")
    # unaccent() no es IMMUTABLE (depende del diccionario configurado); este envoltorio fija el
    # diccionario para poder usarlo en un índice.
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.f_unaccent(text) RETURNS text
        LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT
        AS $$ SELECT public.unaccent('public.unaccent'::regdictionary, $1) $$
        """
    )
    op.execute(
        r"""
        CREATE OR REPLACE FUNCTION public.normalizar_nombre(text) RETURNS text
        LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT
        AS $$ SELECT regexp_replace(translate(lower(public.f_unaccent($1)), 'y', 'i'),
                                    '(.)\1+', '\1', 'g') $$
        """
    )
    op.execute(
        "CREATE INDEX ix_dinosaurios_nombre_normalizado_trgm ON dinosaurios "
        "USING gin (public.normalizar_nombre(nombre) gin_trgm_ops)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_dinosaurios_nombre_normalizado_trgm")
    op.execute("DROP FUNCTION IF EXISTS public.normalizar_nombre(text)")
    op.execute("DROP FUNCTION IF EXISTS public.f_unaccent(text)")
    # La extensión unaccent no se elimina (igual que vector y pg_trgm en 0001).
