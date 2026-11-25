"""Dependencias de FastAPI: sesión de base de datos y usuario autenticado."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.db import obtener_sesion
from app.core.seguridad import TokenInvalido, leer_token_acceso
from app.models import Rol, Usuario

esquema_bearer = HTTPBearer(auto_error=False)

SesionDB = Annotated[Session, Depends(obtener_sesion)]
Credenciales = Annotated[HTTPAuthorizationCredentials | None, Depends(esquema_bearer)]

NO_AUTENTICADO = HTTPException(
    status.HTTP_401_UNAUTHORIZED,
    "Sesión no válida o vencida.",
    headers={"WWW-Authenticate": "Bearer"},
)


def _usuario_del_token(token: str, sesion: Session) -> Usuario:
    try:
        usuario_id = leer_token_acceso(token)
    except TokenInvalido:
        raise NO_AUTENTICADO from None
    usuario = sesion.get(Usuario, usuario_id)
    # Si la cuenta se borró, el token deja de servir aunque no haya vencido.
    if usuario is None:
        raise NO_AUTENTICADO
    return usuario


def usuario_actual(credenciales: Credenciales, sesion: SesionDB) -> Usuario:
    if credenciales is None:
        raise NO_AUTENTICADO
    return _usuario_del_token(credenciales.credentials, sesion)


def usuario_opcional(credenciales: Credenciales, sesion: SesionDB) -> Usuario | None:
    """Sin encabezado: anónimo. Con encabezado inválido: 401 (no se ignora en silencio)."""
    if credenciales is None:
        return None
    return _usuario_del_token(credenciales.credentials, sesion)


def requiere_admin(usuario: Annotated[Usuario, Depends(usuario_actual)]) -> Usuario:
    if usuario.rol != Rol.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No tienes permiso para esta acción.")
    return usuario


UsuarioActual = Annotated[Usuario, Depends(usuario_actual)]
UsuarioOpcional = Annotated[Usuario | None, Depends(usuario_opcional)]
