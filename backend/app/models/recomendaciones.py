"""Interacciones (señales de gusto), modelos entrenados y recomendaciones calculadas."""

import enum
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, ConFechaCreacion, enum_texto


class TipoInteraccion(enum.StrEnum):
    VISTA = "vista"
    BUSQUEDA = "busqueda"
    ME_GUSTA = "me_gusta"
    FAVORITO = "favorito"
    NO_ME_INTERESA = "no_me_interesa"


# Pesos de cada señal para la red neuronal (DECISIONES del proyecto).
PESOS_INTERACCION: dict[TipoInteraccion, int] = {
    TipoInteraccion.VISTA: 1,
    TipoInteraccion.BUSQUEDA: 2,
    TipoInteraccion.ME_GUSTA: 4,
    TipoInteraccion.FAVORITO: 5,
    TipoInteraccion.NO_ME_INTERESA: -3,
}


# Tipos que representan el ESTADO actual (lo que el usuario tiene marcado): un registro como máximo
# por usuario y dinosaurio. Vista y búsqueda son EVENTOS y se acumulan.
TIPOS_ESTADO = (TipoInteraccion.ME_GUSTA, TipoInteraccion.FAVORITO, TipoInteraccion.NO_ME_INTERESA)
TIPOS_EVENTO = (TipoInteraccion.VISTA, TipoInteraccion.BUSQUEDA)


class Interaccion(ConFechaCreacion, Base):
    """Una señal de gusto de un usuario sobre un dinosaurio."""

    __tablename__ = "interacciones"
    __table_args__ = (
        CheckConstraint("duracion_seg IS NULL OR duracion_seg >= 0", name="duracion_no_negativa"),
        Index("ix_interacciones_usuario_fecha", "usuario_id", "created_at"),
        Index(
            "uq_interacciones_estado",
            "usuario_id",
            "dinosaurio_id",
            "tipo",
            unique=True,
            postgresql_where=text("tipo IN ('me_gusta', 'favorito', 'no_me_interesa')"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"))
    dinosaurio_id: Mapped[int] = mapped_column(
        ForeignKey("dinosaurios.id", ondelete="CASCADE"), index=True
    )
    tipo: Mapped[TipoInteraccion] = mapped_column(enum_texto(TipoInteraccion, "tipo"))
    duracion_seg: Mapped[int | None] = mapped_column(Integer)


class Modelo(Base):
    """Versión entrenada del recomendador. Solo una debería estar activa."""

    __tablename__ = "modelos"
    __table_args__ = (
        Index("uq_modelos_activo", "activo", unique=True, postgresql_where=text("activo")),
    )

    version: Mapped[str] = mapped_column(String(30), primary_key=True)
    fecha_entrenamiento: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    metricas: Mapped[dict[str, Any]] = mapped_column(
        JSONB, server_default=text("'{}'::jsonb"), nullable=False
    )
    activo: Mapped[bool] = mapped_column(Boolean, server_default=text("false"), nullable=False)


class Recomendacion(ConFechaCreacion, Base):
    """Recomendación calculada para un usuario con un modelo concreto."""

    __tablename__ = "recomendaciones"

    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True
    )
    dinosaurio_id: Mapped[int] = mapped_column(
        ForeignKey("dinosaurios.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    modelo_version: Mapped[str] = mapped_column(
        ForeignKey("modelos.version", ondelete="CASCADE"), primary_key=True
    )
    score: Mapped[float] = mapped_column(Float)
    explicacion: Mapped[str] = mapped_column(Text)
