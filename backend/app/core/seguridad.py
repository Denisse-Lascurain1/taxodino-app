"""Contraseñas, tokens JWT, tokens de renovación y códigos de correo."""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from functools import lru_cache

import bcrypt
import jwt

from app.core.config import obtener_configuracion

ALGORITMO_JWT = "HS256"
# bcrypt solo usa los primeros 72 bytes de la contraseña: más allá se rechaza (no se trunca).
MAX_BYTES_BCRYPT = 72


class TokenInvalido(Exception):
    """El token de acceso no es válido, venció o no es de tipo acceso."""


def ahora() -> datetime:
    return datetime.now(UTC)


# --- Contraseñas -----------------------------------------------------------------------------


def hashear_password(password: str) -> str:
    sal = bcrypt.gensalt(rounds=obtener_configuracion().bcrypt_costo)
    return bcrypt.hashpw(password.encode("utf-8"), sal).decode("ascii")


def verificar_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("ascii"))
    except ValueError:
        return False


@lru_cache
def hash_falso() -> str:
    """Hash bcrypt de una contraseña aleatoria, con el mismo costo que los reales.

    En login con un usuario inexistente se verifica contra este hash para que el tiempo de
    respuesta sea igual que con un usuario real (no se puede averiguar qué cuentas existen).
    """
    return hashear_password(secrets.token_urlsafe(32))


def simular_verificacion() -> None:
    verificar_password(secrets.token_urlsafe(16), hash_falso())


# --- Token de acceso (JWT) -------------------------------------------------------------------


def crear_token_acceso(usuario_id: int, rol: str) -> tuple[str, int]:
    """(token, segundos de vida). El token lleva el id del usuario, su rol y su tipo."""
    config = obtener_configuracion()
    vida = timedelta(minutes=config.jwt_access_min)
    momento = ahora()
    datos = {
        "sub": str(usuario_id),
        "rol": rol,
        "tipo": "acceso",
        "iat": momento,
        "exp": momento + vida,
    }
    return jwt.encode(datos, config.jwt_secret, algorithm=ALGORITMO_JWT), int(vida.total_seconds())


def leer_token_acceso(token: str) -> int:
    """Devuelve el id del usuario o lanza TokenInvalido."""
    try:
        datos = jwt.decode(
            token,
            obtener_configuracion().jwt_secret,
            algorithms=[ALGORITMO_JWT],
            options={"require": ["sub", "exp", "tipo"]},
        )
    except jwt.PyJWTError as error:
        raise TokenInvalido from error
    if datos.get("tipo") != "acceso":
        raise TokenInvalido
    try:
        return int(datos["sub"])
    except (TypeError, ValueError) as error:
        raise TokenInvalido from error


# --- Tokens opacos (renovación y verificación de correo) -------------------------------------


def nuevo_token_opaco() -> str:
    """Valor aleatorio de alta entropía. Solo se guarda su hash."""
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def expiracion_refresh() -> datetime:
    return ahora() + timedelta(days=obtener_configuracion().jwt_refresh_dias)


# --- Códigos de recuperación -----------------------------------------------------------------


def nuevo_codigo() -> str:
    """Código numérico de 6 dígitos para recuperar la contraseña."""
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_codigo(codigo: str, usuario_id: int) -> str:
    """HMAC con el secreto del servidor: con solo la base no se puede probar los 10⁶ códigos."""
    clave = obtener_configuracion().jwt_secret.encode("utf-8")
    return hmac.new(clave, f"{usuario_id}:{codigo}".encode(), hashlib.sha256).hexdigest()


def comparar_seguro(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))
