"""Pruebas del esquema que no necesitan base de datos."""

from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

from app.models import (
    DIMENSION_EMBEDDING,
    PESOS_INTERACCION,
    Base,
    Dinosaurio,
    Grupo,
    TipoInteraccion,
)

TABLAS_ESPERADAS = {
    "periodos",
    "dietas",
    "paises",
    "dinosaurios",
    "registros_fosiles",
    "curiosidades",
    "imagenes",
    "usuarios",
    "preferencias_usuario",
    "refresh_tokens",
    "favoritos",
    "interacciones",
    "modelos",
    "recomendaciones",
    "tokens_correo",
}


def test_estan_todas_las_tablas() -> None:
    assert set(Base.metadata.tables) == TABLAS_ESPERADAS


def test_dimension_embedding_es_64() -> None:
    assert DIMENSION_EMBEDDING == 64
    ddl = str(CreateTable(Dinosaurio.__table__).compile(dialect=postgresql.dialect()))
    assert "VECTOR(64)" in ddl


def test_nombre_cientifico_es_unico() -> None:
    assert Dinosaurio.__table__.c.nombre_cientifico.unique


def test_pesos_de_interaccion() -> None:
    assert PESOS_INTERACCION == {
        TipoInteraccion.VISTA: 1,
        TipoInteraccion.BUSQUEDA: 2,
        TipoInteraccion.ME_GUSTA: 4,
        TipoInteraccion.FAVORITO: 5,
        TipoInteraccion.NO_ME_INTERESA: -3,
    }


def test_grupo_incluye_aves() -> None:
    # Las aves son dinosaurios: deben poder clasificarse como tales.
    assert Grupo.AVE.value == "ave"


def test_datos_de_usuario_se_borran_en_cascada() -> None:
    # Borrado de cuenta: toda FK hacia usuarios debe ser ON DELETE CASCADE.
    for tabla in Base.metadata.tables.values():
        for fk in tabla.foreign_keys:
            if fk.column.table.name == "usuarios":
                assert fk.ondelete == "CASCADE", f"{tabla.name}.{fk.parent.name}"
