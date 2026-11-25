"""Tokens de correo (verificación y recuperación) y un estado por usuario, dinosaurio y tipo.

Revision ID: 0003
Revises: 0002
Fecha: 2026-11-25
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tokens_correo",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column(
            "tipo",
            sa.Enum(
                "verificacion",
                "recuperacion",
                name="tipo_token",
                native_enum=False,
                create_constraint=True,
                length=30,
            ),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("expira", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("intentos", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
            name=op.f("fk_tokens_correo_usuario_id_usuarios"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tokens_correo")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_tokens_correo_token_hash")),
    )
    op.create_index(op.f("ix_tokens_correo_usuario_id"), "tokens_correo", ["usuario_id"])

    # Me gusta, favorito y no me interesa son ESTADOS: un registro como máximo por par y tipo.
    op.execute(
        """
        DELETE FROM interacciones a USING interacciones b
        WHERE a.tipo IN ('me_gusta', 'favorito', 'no_me_interesa')
          AND a.usuario_id = b.usuario_id AND a.dinosaurio_id = b.dinosaurio_id
          AND a.tipo = b.tipo AND a.id < b.id
        """
    )
    op.create_index(
        "uq_interacciones_estado",
        "interacciones",
        ["usuario_id", "dinosaurio_id", "tipo"],
        unique=True,
        postgresql_where=sa.text("tipo IN ('me_gusta', 'favorito', 'no_me_interesa')"),
    )


def downgrade() -> None:
    op.drop_index("uq_interacciones_estado", table_name="interacciones")
    op.drop_index(op.f("ix_tokens_correo_usuario_id"), table_name="tokens_correo")
    op.drop_table("tokens_correo")
