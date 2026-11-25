"""Modelos SQLAlchemy de Taxodino. Importarlos aquí registra todas las tablas en `Base.metadata`."""

from app.models.base import DIMENSION_EMBEDDING, Base
from app.models.catalogos import Dieta, Pais, Periodo
from app.models.dinosaurios import (
    NOMBRES_GRUPO,
    Curiosidad,
    Dinosaurio,
    Grupo,
    Imagen,
    RegistroFosil,
)
from app.models.recomendaciones import (
    PESOS_INTERACCION,
    Interaccion,
    Modelo,
    Recomendacion,
    TipoInteraccion,
)
from app.models.usuarios import (
    Favorito,
    PreferenciaUsuario,
    RefreshToken,
    Rol,
    TipoPreferencia,
    TipoTokenCorreo,
    TokenCorreo,
    Usuario,
)

__all__ = [
    "DIMENSION_EMBEDDING",
    "NOMBRES_GRUPO",
    "PESOS_INTERACCION",
    "Base",
    "Curiosidad",
    "Dieta",
    "Dinosaurio",
    "Favorito",
    "Grupo",
    "Imagen",
    "Interaccion",
    "Modelo",
    "Pais",
    "Periodo",
    "PreferenciaUsuario",
    "Recomendacion",
    "RefreshToken",
    "RegistroFosil",
    "Rol",
    "TipoInteraccion",
    "TipoPreferencia",
    "TipoTokenCorreo",
    "TokenCorreo",
    "Usuario",
]
