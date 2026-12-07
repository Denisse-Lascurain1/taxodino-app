"""Dinosaurios y sus datos asociados: registros fósiles, curiosidades e imágenes."""

import enum
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import DIMENSION_EMBEDDING, Base, enum_texto
from app.models.catalogos import Dieta, Pais, Periodo

# Nombre visible de cada grupo (para el cuestionario, los filtros y la ficha).
NOMBRES_GRUPO = {
    "teropodo": "Terópodo",
    "ave": "Ave primitiva",
    "sauropodomorfo": "Sauropodomorfo",
    "ornitopodo": "Ornitópodo",
    "ceratopsio": "Ceratopsio",
    "paquicefalosaurio": "Paquicefalosaurio",
    "estegosaurio": "Estegosaurio",
    "anquilosaurio": "Anquilosaurio",
    "ornitisquio_basal": "Ornitisquio basal",
}


class Grupo(enum.StrEnum):
    """Grupo del dinosaurio, derivado de la clasificación de PBDB. Define su silueta."""

    TEROPODO = "teropodo"
    AVE = "ave"
    SAUROPODOMORFO = "sauropodomorfo"
    ORNITOPODO = "ornitopodo"
    CERATOPSIO = "ceratopsio"
    PAQUICEFALOSAURIO = "paquicefalosaurio"
    ESTEGOSAURIO = "estegosaurio"
    ANQUILOSAURIO = "anquilosaurio"
    ORNITISQUIO_BASAL = "ornitisquio_basal"


class Dinosaurio(Base):
    """Un dinosaurio del catálogo. Los campos sin dato real quedan en NULL."""

    __tablename__ = "dinosaurios"
    __table_args__ = (
        CheckConstraint("longitud_m IS NULL OR longitud_m > 0", name="longitud_positiva"),
        CheckConstraint("peso_kg IS NULL OR peso_kg > 0", name="peso_positivo"),
        CheckConstraint("altura_m IS NULL OR altura_m > 0", name="altura_positiva"),
        # Búsqueda tolerante a errores (pg_trgm).
        Index(
            "ix_dinosaurios_nombre_trgm",
            "nombre",
            postgresql_using="gin",
            postgresql_ops={"nombre": "gin_trgm_ops"},
        ),
        Index(
            "ix_dinosaurios_nombre_cientifico_trgm",
            "nombre_cientifico",
            postgresql_using="gin",
            postgresql_ops={"nombre_cientifico": "gin_trgm_ops"},
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(150))
    nombre_cientifico: Mapped[str] = mapped_column(String(150), unique=True)
    grupo: Mapped[Grupo | None] = mapped_column(enum_texto(Grupo, "grupo"))
    periodo_id: Mapped[int | None] = mapped_column(
        ForeignKey("periodos.id", ondelete="SET NULL"), index=True
    )
    dieta_id: Mapped[int | None] = mapped_column(
        ForeignKey("dietas.id", ondelete="SET NULL"), index=True
    )
    longitud_m: Mapped[float | None] = mapped_column(Float)
    peso_kg: Mapped[float | None] = mapped_column(Float)
    altura_m: Mapped[float | None] = mapped_column(Float)
    descripcion: Mapped[str | None] = mapped_column(Text)
    fuente_descripcion: Mapped[str | None] = mapped_column(Text)
    wikidata_id: Mapped[str | None] = mapped_column(String(20), unique=True)
    pbdb_id: Mapped[int | None] = mapped_column(Integer, unique=True)
    # Especie tipo del género (fuente en `fuentes.especie_tipo`) y sus especies válidas (PBDB).
    especie_tipo: Mapped[str | None] = mapped_column(String(200))
    especies: Mapped[list[str]] = mapped_column(
        ARRAY(String(200)), server_default=text("'{}'"), nullable=False
    )
    # Solo para buscar: especies completas y abreviadas ("Tyrannosaurus rex, T. rex").
    # Lo llena el seed.
    texto_busqueda: Mapped[str | None] = mapped_column(Text)
    descubridor: Mapped[str | None] = mapped_column(String(300))
    anio_descubrimiento: Mapped[int | None] = mapped_column(SmallInteger)
    # Atribución por campo: {"altura_m": {"fuente": "Wikidata", "url": "...", "licencia": "CC0"}}.
    fuentes: Mapped[dict[str, Any]] = mapped_column(
        JSONB, server_default=text("'{}'::jsonb"), nullable=False
    )
    embedding: Mapped[list[float] | None] = mapped_column(Vector(DIMENSION_EMBEDDING))

    periodo: Mapped[Periodo | None] = relationship(lazy="joined")
    dieta: Mapped[Dieta | None] = relationship(lazy="joined")
    imagen_principal: Mapped["Imagen | None"] = relationship(
        primaryjoin="and_(Imagen.dinosaurio_id == Dinosaurio.id, Imagen.es_principal)",
        viewonly=True,
        uselist=False,
        lazy="selectin",
    )
    registros_fosiles: Mapped[list["RegistroFosil"]] = relationship(
        back_populates="dinosaurio", cascade="all, delete-orphan", passive_deletes=True
    )
    curiosidades: Mapped[list["Curiosidad"]] = relationship(
        back_populates="dinosaurio", cascade="all, delete-orphan", passive_deletes=True
    )
    imagenes: Mapped[list["Imagen"]] = relationship(
        back_populates="dinosaurio", cascade="all, delete-orphan", passive_deletes=True
    )


class RegistroFosil(Base):
    """Un hallazgo fósil (ocurrencia de PBDB)."""

    __tablename__ = "registros_fosiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dinosaurio_id: Mapped[int] = mapped_column(
        ForeignKey("dinosaurios.id", ondelete="CASCADE"), index=True
    )
    pais_id: Mapped[int | None] = mapped_column(
        ForeignKey("paises.id", ondelete="SET NULL"), index=True
    )
    lat: Mapped[float | None] = mapped_column(Float)
    lng: Mapped[float | None] = mapped_column(Float)
    formacion: Mapped[str | None] = mapped_column(String(200))
    edad_ma: Mapped[float | None] = mapped_column(Float)
    paleodb_id: Mapped[int | None] = mapped_column(Integer, unique=True)

    dinosaurio: Mapped[Dinosaurio] = relationship(back_populates="registros_fosiles")
    pais: Mapped[Pais | None] = relationship(lazy="joined")


class Curiosidad(Base):
    """Curiosidad derivada de datos reales, con su fuente. Nunca texto inventado."""

    __tablename__ = "curiosidades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dinosaurio_id: Mapped[int] = mapped_column(
        ForeignKey("dinosaurios.id", ondelete="CASCADE"), index=True
    )
    texto: Mapped[str] = mapped_column(Text)
    fuente: Mapped[str] = mapped_column(Text)

    dinosaurio: Mapped[Dinosaurio] = relationship(back_populates="curiosidades")


class Imagen(Base):
    """Imagen con licencia libre de Wikimedia Commons, con autor y licencia."""

    __tablename__ = "imagenes"
    __table_args__ = (
        # Como máximo una imagen principal por dinosaurio.
        Index(
            "uq_imagenes_principal",
            "dinosaurio_id",
            unique=True,
            postgresql_where=text("es_principal"),
        ),
        CheckConstraint(
            "tipo IS NULL OR tipo IN ('fosil', 'ilustracion', 'diagrama', 'modelo', 'mapa')",
            name="tipo_valido",
        ),
        CheckConstraint(
            "(ancho IS NULL OR ancho > 0) AND (alto IS NULL OR alto > 0)",
            name="medidas_positivas",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dinosaurio_id: Mapped[int] = mapped_column(
        ForeignKey("dinosaurios.id", ondelete="CASCADE"), index=True
    )
    url: Mapped[str] = mapped_column(Text)
    # Miniaturas de Commons (ADR-0019): ~960 px para listas y tarjetas, ~1280 px para la ficha.
    miniatura: Mapped[str | None] = mapped_column(Text)
    miniatura_grande: Mapped[str | None] = mapped_column(Text)
    # Medidas del original en píxeles: la app elige el alto según la proporción.
    ancho: Mapped[int | None] = mapped_column(Integer)
    alto: Mapped[int | None] = mapped_column(Integer)
    # "fosil", "ilustracion", "diagrama", "modelo" o "mapa", según las categorías de Commons;
    # None si no lo dicen.
    tipo: Mapped[str | None] = mapped_column(String(20))
    autor: Mapped[str] = mapped_column(Text)
    licencia: Mapped[str] = mapped_column(String(100))
    url_fuente: Mapped[str] = mapped_column(Text)
    es_principal: Mapped[bool] = mapped_column(
        Boolean, server_default=text("false"), nullable=False
    )

    dinosaurio: Mapped[Dinosaurio] = relationship(back_populates="imagenes")
