"""Esquemas del catálogo, la búsqueda y las señales."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.comunes import Entrada

TipoImagen = Literal["fosil", "ilustracion", "diagrama", "modelo", "mapa"]


class DinosaurioResumen(BaseModel):
    id: int
    nombre: str
    grupo: str | None
    grupo_nombre: str | None
    periodo_texto: str | None  # "Jurásico Superior" o "Entre … y …" (ADR-0010)
    dieta_texto: str | None  # "Herbívoro (inferida por su grupo)" si es heredada
    miniatura: str | None  # ~960 px de ancho (ADR-0019)
    imagen_ancho: int | None  # medidas del original: la app elige el alto según la proporción
    imagen_alto: int | None
    imagen_tipo: TipoImagen | None
    silueta: str  # grupo o "generica": se usa cuando no hay imagen libre
    ficha_completa: bool  # indicador visual, nunca un filtro


class ImagenSalida(BaseModel):
    url: str
    miniatura: str | None  # ~960 px, para listas y tarjetas
    miniatura_grande: str | None  # ~1280 px, para la ficha
    ancho: int | None
    alto: int | None
    # Según las categorías de Commons; None si no lo dicen. La app lo muestra en el crédito.
    tipo: TipoImagen | None
    autor: str
    licencia: str
    url_fuente: str


class CuriosidadSalida(BaseModel):
    texto: str
    fuente: str


class PaisHallazgo(BaseModel):
    iso: str
    nombre: str
    registros: int


class MiEstado(BaseModel):
    favorito: bool
    me_gusta: bool
    no_me_interesa: bool


class Medidas(BaseModel):
    longitud_m: float | None
    peso_kg: float | None
    altura_m: float | None


class DinosaurioDetalle(DinosaurioResumen):
    nombre_cientifico: str
    especie_tipo: str | None  # vacía si ninguna fuente la indica (no se deduce)
    especies: list[str]  # especies válidas del género según PBDB
    descripcion: str | None
    fuente_descripcion: str | None
    # Solo si no hay dieta: por qué falta. La app muestra «Dieta: Sin datos confiables» y esta nota.
    dieta_nota: str | None
    medidas: Medidas  # solo se muestran las que existen
    descubridor: str | None
    anio_descubrimiento: int | None
    imagen: ImagenSalida | None
    curiosidades: list[CuriosidadSalida]
    paises: list[PaisHallazgo]
    url_pbdb: str | None
    url_wikidata: str | None
    mi_estado: MiEstado | None  # solo con sesión iniciada


class GrupoFavorito(BaseModel):
    """Grupo presente en los favoritos del usuario, para filtrar la lista."""

    valor: str
    nombre: str
    silueta: str
    favoritos: int


class ResultadoBusqueda(DinosaurioResumen):
    puntuacion: float


class Recomendacion(DinosaurioResumen):
    puntuacion: float  # 0 a 1: fracción de las preguntas respondidas que coinciden
    explicacion: str  # "Porque te gustan los terópodos del Cretácico Superior."


class Recomendaciones(BaseModel):
    # "gustos": según el cuestionario; "fichas_completas": no hay cuestionario (ADR-0015).
    basado_en: Literal["gustos", "fichas_completas"]
    elementos: list[Recomendacion]


class InteraccionEntrada(Entrada):
    dinosaurio_id: int = Field(ge=1)
    tipo: Literal["vista", "busqueda"]
    duracion_seg: int | None = Field(default=None, ge=0, le=3600)
