"""Configuración del backend, leída de variables de entorno o de `.env`."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    """Valores de configuración. Nunca se ponen secretos reales aquí."""

    model_config = SettingsConfigDict(
        # Se busca el .env en la raíz del repo y, si existe, en backend/.
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    entorno: str = Field(default="desarrollo", alias="ENTORNO")

    # Conexión pooled de Neon (postgresql+psycopg://...-pooler...): la usa la app.
    database_url: str = Field(default="", alias="DATABASE_URL")
    # Conexión directa de Neon (postgresql+psycopg://...): la usa Alembic.
    database_url_directa: str = Field(default="", alias="DATABASE_URL_DIRECTA")

    jwt_secret: str = Field(default="", alias="JWT_SECRET")
    jwt_access_min: int = Field(default=15, alias="JWT_ACCESS_MIN")
    jwt_refresh_dias: int = Field(default=7, alias="JWT_REFRESH_DIAS")

    # Orígenes permitidos para CORS, separados por comas.
    cors_origins: str = Field(default="http://localhost:8081", alias="CORS_ORIGINS")

    @property
    def lista_cors(self) -> list[str]:
        """Devuelve los orígenes de CORS como lista, sin espacios ni vacíos."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def obtener_configuracion() -> Configuracion:
    """Devuelve la configuración (una sola instancia por proceso)."""
    return Configuracion()
