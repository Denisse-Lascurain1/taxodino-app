"""Perfil, cambio de contraseña, gustos y borrado de cuenta."""

import logging

from fastapi import HTTPException, status
from sqlalchemy import delete, distinct, select
from sqlalchemy.orm import Session

from app.core import seguridad as S
from app.models import Dieta, Grupo, Pais, Periodo, PreferenciaUsuario, TipoPreferencia, Usuario
from app.schemas.auth import TokensSalida
from app.schemas.perfil import CambioContrasena, Gustos, GustosSalida, PerfilActualizar
from app.services import auth, recomendaciones

registro = logging.getLogger("taxodino.perfil")
CONTRASENA_INCORRECTA = "Contraseña incorrecta."


def actualizar(sesion: Session, usuario: Usuario, datos: PerfilActualizar) -> Usuario:
    if datos.username is not None and datos.username != usuario.username:
        ocupado = sesion.scalar(select(Usuario.id).where(Usuario.username == datos.username))
        if ocupado:
            raise HTTPException(
                status.HTTP_409_CONFLICT, "Ese nombre de usuario no está disponible."
            )
        usuario.username = datos.username
    if datos.nombre is not None:
        usuario.nombre = datos.nombre
    sesion.commit()
    return usuario


def cambiar_contrasena(sesion: Session, usuario: Usuario, datos: CambioContrasena) -> TokensSalida:
    """Cierra todas las sesiones y entrega un par de tokens nuevo para este dispositivo."""
    if not S.verificar_password(datos.actual, usuario.password_hash):
        raise HTTPException(status.HTTP_403_FORBIDDEN, CONTRASENA_INCORRECTA)
    usuario.password_hash = S.hashear_password(datos.nueva)
    auth.revocar_todos(sesion, usuario.id)
    return auth.emitir_tokens(sesion, usuario)


def borrar_cuenta(sesion: Session, usuario: Usuario, password: str) -> None:
    """Borra la cuenta y, en cascada, gustos, favoritos, interacciones, recomendaciones y tokens."""
    if not S.verificar_password(password, usuario.password_hash):
        raise HTTPException(status.HTTP_403_FORBIDDEN, CONTRASENA_INCORRECTA)
    sesion.execute(delete(Usuario).where(Usuario.id == usuario.id))
    sesion.commit()
    registro.info("Cuenta eliminada")  # sin id, nombre ni correo


# --- Gustos (cuestionario, ADR-0009) ----------------------------------------------------------


def obtener_gustos(sesion: Session, usuario: Usuario) -> GustosSalida:
    filas = sesion.execute(
        select(PreferenciaUsuario.tipo, PreferenciaUsuario.valor)
        .where(PreferenciaUsuario.usuario_id == usuario.id)
        .order_by(PreferenciaUsuario.tipo, PreferenciaUsuario.valor)
    ).all()
    gustos: dict[str, list[str]] = {t.value: [] for t in TipoPreferencia}
    for tipo, valor in filas:
        gustos[str(tipo)].append(valor)
    return GustosSalida(**gustos)


def valores_validos(sesion: Session) -> dict[str, set[str]]:
    regiones = set(sesion.scalars(select(Pais.iso))) | {
        c for c in sesion.scalars(select(distinct(Pais.continente))) if c
    }
    return {
        "dieta": set(sesion.scalars(select(Dieta.nombre))),
        "periodo": set(sesion.scalars(select(Periodo.nombre))),
        "grupo": {g.value for g in Grupo},
        "region": regiones,
    }


def validar_gustos(sesion: Session, gustos: Gustos) -> dict[str, set[str]]:
    """422 si algún valor no está en los catálogos. Devuelve los valores válidos por tipo."""
    validos = valores_validos(sesion)
    errores = [
        {"campo": tipo, "mensaje": f"Valor no reconocido: {valor}"}
        for tipo in validos
        for valor in getattr(gustos, tipo)
        if valor not in validos[tipo]
    ]
    if errores:
        raise HTTPException(422, {"detalle": "Datos inválidos.", "errores": errores})
    return validos


def reemplazar_gustos(sesion: Session, usuario: Usuario, gustos: Gustos) -> GustosSalida:
    validos = validar_gustos(sesion, gustos)
    sesion.execute(delete(PreferenciaUsuario).where(PreferenciaUsuario.usuario_id == usuario.id))
    for tipo in validos:
        for valor in getattr(gustos, tipo):
            sesion.add(PreferenciaUsuario(usuario_id=usuario.id, tipo=tipo, valor=valor))
    sesion.commit()
    recomendaciones.gustos_cambiaron(usuario.id)
    return obtener_gustos(sesion, usuario)
