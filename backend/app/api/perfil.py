"""Perfil, gustos, cambio de contraseña y borrado de cuenta: /v1/perfil/..."""

from fastapi import APIRouter, HTTPException, Request, status

from app.core import limite as Lim
from app.core.dependencias import SesionDB, UsuarioActual
from app.schemas.auth import TokensSalida, UsuarioSalida
from app.schemas.comunes import Error
from app.schemas.perfil import (
    BorrarCuenta,
    CambioContrasena,
    Gustos,
    GustosSalida,
    PerfilActualizar,
)
from app.services import perfil

router = APIRouter(prefix="/perfil", tags=["perfil"], responses={401: {"model": Error}})


@router.get("", summary="Ver mi perfil")
def ver(usuario: UsuarioActual) -> UsuarioSalida:
    """Incluye `email_verificado` para que la app muestre un aviso si falta verificar."""
    return UsuarioSalida.model_validate(usuario, from_attributes=True)


@router.patch("", responses={409: {"model": Error}}, summary="Editar nombre o usuario")
def editar(datos: PerfilActualizar, usuario: UsuarioActual, sesion: SesionDB) -> UsuarioSalida:
    return UsuarioSalida.model_validate(
        perfil.actualizar(sesion, usuario, datos), from_attributes=True
    )


@router.post("/contrasena", responses={403: {"model": Error}}, summary="Cambiar la contraseña")
def cambiar_contrasena(
    datos: CambioContrasena, request: Request, usuario: UsuarioActual, sesion: SesionDB
) -> TokensSalida:
    """Cierra las demás sesiones y entrega tokens nuevos para este dispositivo."""
    Lim.limitador.comprobar(f"login-ip:{Lim.ip_cliente(request)}", Lim.LOGIN_POR_IP)
    return perfil.cambiar_contrasena(sesion, usuario, datos)


@router.delete(
    "",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={403: {"model": Error}, 429: {"model": Error}},
    summary="Borrar mi cuenta",
)
def borrar(datos: BorrarCuenta, request: Request, usuario: UsuarioActual, sesion: SesionDB) -> None:
    """Pide la contraseña actual. Borra la cuenta y todo lo que depende de ella: gustos,
    favoritos, interacciones, recomendaciones y tokens. No se puede deshacer."""
    Lim.limitador.comprobar(f"login-ip:{Lim.ip_cliente(request)}", Lim.LOGIN_POR_IP)
    clave = f"login-cuenta:{usuario.username}"
    Lim.limitador.comprobar(clave, Lim.LOGIN_POR_CUENTA, registrar=False)
    try:
        perfil.borrar_cuenta(sesion, usuario, datos.password)
    except HTTPException as error:
        if error.status_code == status.HTTP_403_FORBIDDEN:  # contraseña incorrecta
            Lim.limitador.registrar(clave, Lim.LOGIN_POR_CUENTA)
        raise


@router.get("/gustos", summary="Ver mis gustos")
def ver_gustos(usuario: UsuarioActual, sesion: SesionDB) -> GustosSalida:
    return perfil.obtener_gustos(sesion, usuario)


@router.put("/gustos", summary="Guardar mis gustos (reemplaza los anteriores)")
def guardar_gustos(gustos: Gustos, usuario: UsuarioActual, sesion: SesionDB) -> GustosSalida:
    """Dieta, periodo, grupo y región (ADR-0009); hasta 5 valores por tipo, validados contra los
    catálogos."""
    return perfil.reemplazar_gustos(sesion, usuario, gustos)
