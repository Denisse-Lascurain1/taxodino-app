"""Configuración del backend, leída de variables de entorno o de `.env`."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

LONGITUD_MINIMA_JWT_SECRET = 32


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

    # --- Autenticación ---
    jwt_secret: str = Field(default="", alias="JWT_SECRET")
    jwt_access_min: int = Field(default=15, alias="JWT_ACCESS_MIN")
    jwt_refresh_dias: int = Field(default=7, alias="JWT_REFRESH_DIAS")
    # Costo de bcrypt. 12 en producción; las pruebas usan 4 para ir rápido.
    bcrypt_costo: int = Field(default=12, ge=4, le=15, alias="BCRYPT_COSTO")

    # --- Red ---
    # Orígenes permitidos para CORS, separados por comas.
    cors_origins: str = Field(default="http://localhost:8081", alias="CORS_ORIGINS")
    # Cuántos proxies de confianza agregan su IP al final de X-Forwarded-For (Render: 1; local: 0).
    proxies_confiables: int = Field(default=0, ge=0, le=5, alias="PROXIES_CONFIABLES")
    # URL pública de la API, para los enlaces de los correos (p. ej. https://taxodino-api.onrender.com).
    url_publica_api: str = Field(default="http://localhost:8000", alias="URL_PUBLICA_API")

    # --- Correo (ADR-0012) ---
    email_proveedor: str = Field(default="consola", alias="EMAIL_PROVEEDOR")  # consola | brevo
    email_api_key: str = Field(default="", alias="EMAIL_API_KEY")
    email_remitente: str = Field(default="no-responder@ejemplo.com", alias="EMAIL_REMITENTE")
    email_remitente_nombre: str = Field(default="Taxodino", alias="EMAIL_REMITENTE_NOMBRE")

    @property
    def lista_cors(self) -> list[str]:
        """Devuelve los orígenes de CORS como lista, sin espacios ni vacíos."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


def validar_configuracion(config: Configuracion) -> None:
    """Detiene el arranque si falta algo imprescindible. Nunca muestra el valor de los secretos."""
    if len(config.jwt_secret) < LONGITUD_MINIMA_JWT_SECRET:
        raise RuntimeError(
            f"JWT_SECRET falta o tiene menos de {LONGITUD_MINIMA_JWT_SECRET} caracteres. "
            'Genera uno con: python -c "import secrets; print(secrets.token_urlsafe(64))"'
        )
    if config.email_proveedor not in ("consola", "brevo"):
        raise RuntimeError("EMAIL_PROVEEDOR debe ser 'consola' o 'brevo'.")
    if config.email_proveedor == "brevo" and not config.email_api_key:
        raise RuntimeError("EMAIL_PROVEEDOR=brevo requiere EMAIL_API_KEY.")


@lru_cache
def obtener_configuracion() -> Configuracion:
    """Devuelve la configuración (una sola instancia por proceso)."""
    return Configuracion()
