"""Usuarios, sus preferencias, tokens de renovación y favoritos.

Todo lo que depende de `usuarios` se borra en cascada (borrado de cuenta desde la app).
"""

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, ConFechaCreacion, enum_texto


class Rol(enum.StrEnum):
    USUARIO = "usuario"
    ADMIN = "admin"


class Usuario(ConFechaCreacion, Base):
    """Cuenta de usuario. La contraseña solo se guarda como hash bcrypt."""

    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    username: Mapped[str] = mapped_column(String(20), unique=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    rol: Mapped[Rol] = mapped_column(
        enum_texto(Rol, "rol"), server_default=Rol.USUARIO.value, nullable=False
    )
    email_verificado: Mapped[bool] = mapped_column(
        Boolean, server_default=text("false"), nullable=False
    )
    # Usuarios generados para entrenar el modelo; nunca se mezclan con los reales en métricas.
    es_sintetico: Mapped[bool] = mapped_column(
        Boolean, server_default=text("false"), nullable=False
    )


class TipoPreferencia(enum.StrEnum):
    """Preguntas del cuestionario de gustos (ADR-0009: "grupo" reemplaza a "tamaño")."""

    DIETA = "dieta"
    PERIODO = "periodo"
    GRUPO = "grupo"  # valores de dinosaurios.grupo (teropodo, sauropodomorfo, ave…)
    REGION = "region"  # continente o país de los hallazgos


class PreferenciaUsuario(Base):
    """Una respuesta del cuestionario de gustos. Un usuario puede elegir varios valores por tipo."""

    __tablename__ = "preferencias_usuario"

    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True
    )
    tipo: Mapped[TipoPreferencia] = mapped_column(
        enum_texto(TipoPreferencia, "tipo_preferencia"), primary_key=True
    )
    valor: Mapped[str] = mapped_column(String(60), primary_key=True)


class RefreshToken(ConFechaCreacion, Base):
    """Token de renovación (7 días). Se guarda solo su hash y se puede revocar."""

    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True
    )
    token_hash: Mapped[str] = mapped_column(String(128), unique=True)
    expira: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revocado: Mapped[bool] = mapped_column(Boolean, server_default=text("false"), nullable=False)


class TipoTokenCorreo(enum.StrEnum):
    VERIFICACION = "verificacion"  # enlace, 24 h
    RECUPERACION = "recuperacion"  # código de 6 dígitos, 15 min, máximo 5 intentos


class TokenCorreo(ConFechaCreacion, Base):
    """Token de un solo uso enviado por correo. Se guarda solo su hash."""

    __tablename__ = "tokens_correo"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True
    )
    tipo: Mapped[TipoTokenCorreo] = mapped_column(enum_texto(TipoTokenCorreo, "tipo_token"))
    token_hash: Mapped[str] = mapped_column(String(128), unique=True)
    expira: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    usado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    intentos: Mapped[int] = mapped_column(Integer, server_default=text("0"), nullable=False)


class Favorito(ConFechaCreacion, Base):
    """Dinosaurio marcado como favorito por un usuario."""

    __tablename__ = "favoritos"

    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True
    )
    dinosaurio_id: Mapped[int] = mapped_column(
        ForeignKey("dinosaurios.id", ondelete="CASCADE"), primary_key=True, index=True
    )
