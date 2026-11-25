"""Esquemas de registro, sesión y recuperación de contraseña."""

import re
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, EmailStr, Field

from app.core.seguridad import MAX_BYTES_BCRYPT
from app.schemas.comunes import Entrada

PATRON_USERNAME = re.compile(r"^[a-z0-9_.]{3,20}$")
MIN_PASSWORD, MAX_PASSWORD = 8, 64


def validar_username(valor: str) -> str:
    """3 a 20 caracteres: letras, números, '_' y '.', sin espacios. Se guarda en minúsculas."""
    normalizado = valor.strip().lower()
    if not PATRON_USERNAME.match(normalizado):
        raise ValueError(
            "El nombre de usuario debe tener de 3 a 20 caracteres: letras, números, '_' o '.', "
            "sin espacios."
        )
    return normalizado


def validar_password(valor: str) -> str:
    """De 8 a 64 caracteres y, como máximo, 72 bytes en UTF-8 (límite de bcrypt)."""
    if not MIN_PASSWORD <= len(valor) <= MAX_PASSWORD:
        raise ValueError(f"La contraseña debe tener de {MIN_PASSWORD} a {MAX_PASSWORD} caracteres.")
    if len(valor.encode("utf-8")) > MAX_BYTES_BCRYPT:
        raise ValueError("La contraseña es demasiado larga (usa menos caracteres especiales).")
    return valor


def normalizar_email(valor: str) -> str:
    return valor.strip().lower()


Username = Annotated[str, AfterValidator(validar_username)]
PasswordNueva = Annotated[str, Field(max_length=256), AfterValidator(validar_password)]
Email = Annotated[EmailStr, AfterValidator(normalizar_email)]


class RegistroEntrada(Entrada):
    nombre: str = Field(min_length=1, max_length=100)
    username: Username
    email: Email
    password: PasswordNueva


class LoginEntrada(Entrada):
    # Nombre de usuario o correo.
    identificador: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=256)


class RenovarEntrada(Entrada):
    refresh_token: str = Field(min_length=10, max_length=200)


class CerrarSesionEntrada(RenovarEntrada):
    todas: bool = False


class RecuperarEntrada(Entrada):
    email: Email


class RestablecerEntrada(Entrada):
    email: Email
    codigo: str = Field(pattern=r"^\d{6}$")
    password_nueva: PasswordNueva


class TokensSalida(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105 (no es una contraseña)
    expira_en: int  # segundos de vida del token de acceso


class UsuarioSalida(BaseModel):
    id: int
    nombre: str
    username: str
    email: str
    # La app puede usarse sin verificar el correo; esto solo sirve para mostrar un aviso (ADR-0012).
    email_verificado: bool
    rol: str
    created_at: datetime


class Mensaje(BaseModel):
    detalle: str
