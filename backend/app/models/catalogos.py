"""Catálogos: periodos geológicos, dietas y países."""

from sqlalchemy import CHAR, Float, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Periodo(Base):
    """Periodo geológico (p. ej. "Jurásico Superior"), con edades en millones de años."""

    __tablename__ = "periodos"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(60), unique=True)
    inicio_ma: Mapped[float | None] = mapped_column(Float)
    fin_ma: Mapped[float | None] = mapped_column(Float)


class Dieta(Base):
    """Dieta (carnívoro, herbívoro, omnívoro…)."""

    __tablename__ = "dietas"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(40), unique=True)


class Pais(Base):
    """País actual donde se han hallado fósiles."""

    __tablename__ = "paises"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    iso: Mapped[str] = mapped_column(CHAR(2), unique=True)
    continente: Mapped[str | None] = mapped_column(String(40))
    lat: Mapped[float | None] = mapped_column(Float)
    lng: Mapped[float | None] = mapped_column(Float)
