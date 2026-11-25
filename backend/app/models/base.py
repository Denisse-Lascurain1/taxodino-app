"""Base declarativa común y tipos compartidos por los modelos."""

import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Convención de nombres: hace que Alembic genere nombres estables para índices y restricciones.
CONVENCION_NOMBRES = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# Dimensión de los embeddings de dinosaurios (ADR-0007).
DIMENSION_EMBEDDING = 64


class Base(DeclarativeBase):
    """Base de todos los modelos de Taxodino."""

    metadata = MetaData(naming_convention=CONVENCION_NOMBRES)


def enum_texto(clase: type[enum.Enum], nombre: str) -> Enum:
    """Enum guardado como VARCHAR + CHECK (no como tipo nativo de PostgreSQL).

    Así agregar un valor nuevo es solo cambiar el CHECK, sin ALTER TYPE.
    Se guarda el `value` del enum, no su nombre.
    """
    return Enum(
        clase,
        name=nombre,
        native_enum=False,
        create_constraint=True,
        length=30,
        values_callable=lambda e: [m.value for m in e],
    )


class ConFechaCreacion:
    """Mezcla que agrega `created_at` con la hora del servidor."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
