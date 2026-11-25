"""Rutas de autenticación: /v1/auth/..."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse

from app.core import limite as Lim
from app.core.correo import EnviadorCorreo, obtener_enviador
from app.core.dependencias import SesionDB, UsuarioActual
from app.schemas.auth import (
    CerrarSesionEntrada,
    LoginEntrada,
    Mensaje,
    RecuperarEntrada,
    RegistroEntrada,
    RenovarEntrada,
    RestablecerEntrada,
    TokensSalida,
    UsuarioSalida,
)
from app.schemas.comunes import Error
from app.services import auth

router = APIRouter(prefix="/auth", tags=["autenticación"])
Enviador = Annotated[EnviadorCorreo, Depends(obtener_enviador)]
CREDENCIALES_INVALIDAS = "Credenciales inválidas."


@router.post(
    "/registro",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": Error}, 429: {"model": Error}},
    summary="Crear una cuenta",
)
def registro(
    datos: RegistroEntrada,
    request: Request,
    sesion: SesionDB,
    tareas: BackgroundTasks,
    enviador: Enviador,
) -> UsuarioSalida:
    """Crea la cuenta y envía el enlace de verificación. La app se puede usar sin verificar."""
    Lim.limitador.comprobar(f"registro-ip:{Lim.ip_cliente(request)}", Lim.REGISTRO_POR_IP)
    usuario, token = auth.registrar(sesion, datos)
    tareas.add_task(enviador.enviar, auth.correo_verificacion(usuario, token))
    return UsuarioSalida.model_validate(usuario, from_attributes=True)


@router.post(
    "/login", responses={401: {"model": Error}, 429: {"model": Error}}, summary="Iniciar sesión"
)
def login(datos: LoginEntrada, request: Request, sesion: SesionDB) -> TokensSalida:
    """Acepta nombre de usuario o correo. El mensaje de error no dice cuál de los dos falló."""
    clave_ip = f"login-ip:{Lim.ip_cliente(request)}"
    clave_cuenta = f"login-cuenta:{datos.identificador.strip().lower()}"
    Lim.limitador.comprobar(clave_ip, Lim.LOGIN_POR_IP)
    Lim.limitador.comprobar(clave_cuenta, Lim.LOGIN_POR_CUENTA, registrar=False)
    usuario = auth.autenticar(sesion, datos.identificador, datos.password)
    if usuario is None:
        Lim.limitador.registrar(clave_cuenta, Lim.LOGIN_POR_CUENTA)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, CREDENCIALES_INVALIDAS)
    return auth.emitir_tokens(sesion, usuario)


@router.post("/renovar", responses={401: {"model": Error}}, summary="Renovar la sesión")
def renovar(datos: RenovarEntrada, sesion: SesionDB) -> TokensSalida:
    """Entrega un par nuevo y revoca el token usado (rotación)."""
    return auth.renovar(sesion, datos.refresh_token)


@router.post("/cerrar-sesion", status_code=status.HTTP_204_NO_CONTENT, summary="Cerrar sesión")
def cerrar_sesion(datos: CerrarSesionEntrada, sesion: SesionDB) -> None:
    """Revoca este token de renovación o, con `todas`, todas las sesiones de la cuenta."""
    auth.cerrar_sesion(sesion, datos.refresh_token, datos.todas)


@router.get(
    "/verificar-correo",
    response_class=HTMLResponse,
    summary="Verificar el correo (enlace del correo)",
)
def verificar_correo(
    sesion: SesionDB, token: str = Query(min_length=10, max_length=200)
) -> HTMLResponse:
    ok = auth.verificar_correo(sesion, token)
    titulo = "¡Correo verificado!" if ok else "Enlace inválido o vencido"
    texto = (
        "Ya puedes volver a la app de Taxodino."
        if ok
        else "Pide un enlace nuevo desde tu perfil en la app de Taxodino."
    )
    html = (
        '<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>Taxodino · {titulo}</title></head>"
        '<body style="font-family:sans-serif;text-align:center;padding:3rem 1rem;color:#1B3A2B">'
        f"<h1>{titulo}</h1><p>{texto}</p></body></html>"
    )
    return HTMLResponse(html, status_code=200 if ok else 400)


@router.post(
    "/reenviar-verificacion",
    status_code=status.HTTP_202_ACCEPTED,
    responses={401: {"model": Error}, 429: {"model": Error}},
    summary="Reenviar el enlace de verificación",
)
def reenviar_verificacion(
    usuario: UsuarioActual, sesion: SesionDB, tareas: BackgroundTasks, enviador: Enviador
) -> Mensaje:
    Lim.limitador.comprobar(f"reenviar:{usuario.id}", Lim.REENVIAR_VERIFICACION)
    if usuario.email_verificado:
        return Mensaje(detalle="Tu correo ya está verificado.")
    token = auth.crear_token_verificacion(sesion, usuario)
    sesion.commit()
    tareas.add_task(enviador.enviar, auth.correo_verificacion(usuario, token))
    return Mensaje(detalle="Te enviamos un enlace nuevo.")


@router.post(
    "/recuperar",
    status_code=status.HTTP_202_ACCEPTED,
    responses={429: {"model": Error}},
    summary="Pedir un código para restablecer la contraseña",
)
def recuperar(
    datos: RecuperarEntrada,
    request: Request,
    sesion: SesionDB,
    tareas: BackgroundTasks,
    enviador: Enviador,
) -> Mensaje:
    """Responde lo mismo exista o no la cuenta, para no revelar qué correos están registrados."""
    Lim.limitador.comprobar(f"recuperar-ip:{Lim.ip_cliente(request)}", Lim.RECUPERAR_POR_IP)
    Lim.limitador.comprobar(f"recuperar-correo:{datos.email}", Lim.RECUPERAR_POR_CORREO)
    resultado = auth.solicitar_recuperacion(sesion, datos.email)
    if resultado is not None:
        tareas.add_task(enviador.enviar, auth.correo_recuperacion(*resultado))
    return Mensaje(detalle="Si el correo está registrado, te enviamos un código.")


@router.post(
    "/restablecer",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={400: {"model": Error}, 429: {"model": Error}},
    summary="Restablecer la contraseña con el código",
)
def restablecer(datos: RestablecerEntrada, request: Request, sesion: SesionDB) -> None:
    """Cambia la contraseña y cierra todas las sesiones. Máximo 5 intentos por código."""
    Lim.limitador.comprobar(f"recuperar-ip:{Lim.ip_cliente(request)}", Lim.RECUPERAR_POR_IP)
    auth.restablecer(sesion, datos.email, datos.codigo, datos.password_nueva)
