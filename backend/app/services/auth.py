"""Registro, inicio de sesión, renovación, verificación de correo y recuperación de contraseña."""

from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.core import seguridad as S
from app.core.config import obtener_configuracion
from app.core.correo import Correo
from app.models import RefreshToken, TipoTokenCorreo, TokenCorreo, Usuario
from app.schemas.auth import RegistroEntrada, TokensSalida

VIDA_VERIFICACION = timedelta(hours=24)
VIDA_RECUPERACION = timedelta(minutes=15)
MAX_INTENTOS_CODIGO = 5

CONFLICTO_REGISTRO = "El nombre de usuario o el correo ya están en uso."
SESION_INVALIDA = "Sesión no válida o vencida."
CODIGO_INVALIDO = "Código inválido o vencido."


# --- Registro y verificación -----------------------------------------------------------------


def registrar(sesion: Session, datos: RegistroEntrada) -> tuple[Usuario, str]:
    """Crea la cuenta y su token de verificación. Devuelve (usuario, token en claro)."""
    existe = sesion.scalar(
        select(Usuario.id).where(
            or_(Usuario.username == datos.username, Usuario.email == datos.email)
        )
    )
    if existe:
        raise HTTPException(status.HTTP_409_CONFLICT, CONFLICTO_REGISTRO)
    usuario = Usuario(
        nombre=datos.nombre,
        username=datos.username,
        email=datos.email,
        password_hash=S.hashear_password(datos.password),
    )
    sesion.add(usuario)
    sesion.flush()
    token = crear_token_verificacion(sesion, usuario)
    sesion.commit()
    return usuario, token


def crear_token_verificacion(sesion: Session, usuario: Usuario) -> str:
    token = S.nuevo_token_opaco()
    sesion.add(
        TokenCorreo(
            usuario_id=usuario.id,
            tipo=TipoTokenCorreo.VERIFICACION,
            token_hash=S.hash_token(token),
            expira=S.ahora() + VIDA_VERIFICACION,
        )
    )
    return token


def correo_verificacion(usuario: Usuario, token: str) -> Correo:
    enlace = f"{obtener_configuracion().url_publica_api}/v1/auth/verificar-correo?token={token}"
    return Correo(
        para=usuario.email,
        asunto="Confirma tu correo en Taxodino",
        texto=(
            f"Hola, {usuario.nombre}:\n\n"
            f"Confirma tu correo abriendo este enlace:\n{enlace}\n\n"
            "El enlace vence en 24 horas. Puedes usar la app aunque no lo confirmes.\n"
            "Si no creaste una cuenta en Taxodino, ignora este mensaje."
        ),
    )


def verificar_correo(sesion: Session, token: str) -> bool:
    registro = sesion.scalar(
        select(TokenCorreo).where(
            TokenCorreo.token_hash == S.hash_token(token),
            TokenCorreo.tipo == TipoTokenCorreo.VERIFICACION,
        )
    )
    if registro is None or registro.usado_en is not None or registro.expira <= S.ahora():
        return False
    registro.usado_en = S.ahora()
    usuario = sesion.get(Usuario, registro.usuario_id)
    if usuario is not None:
        usuario.email_verificado = True
    sesion.commit()
    return True


# --- Inicio de sesión y tokens ---------------------------------------------------------------


def autenticar(sesion: Session, identificador: str, password: str) -> Usuario | None:
    """Usuario si las credenciales son correctas. Tarda lo mismo exista o no la cuenta."""
    ident = identificador.strip().lower()
    usuario = sesion.scalar(
        select(Usuario).where(or_(Usuario.username == ident, Usuario.email == ident))
    )
    if usuario is None:
        S.simular_verificacion()  # mismo costo bcrypt que una verificación real
        return None
    return usuario if S.verificar_password(password, usuario.password_hash) else None


def emitir_tokens(sesion: Session, usuario: Usuario) -> TokensSalida:
    acceso, vida = S.crear_token_acceso(usuario.id, str(usuario.rol))
    renovacion = S.nuevo_token_opaco()
    sesion.add(
        RefreshToken(
            usuario_id=usuario.id,
            token_hash=S.hash_token(renovacion),
            expira=S.expiracion_refresh(),
        )
    )
    sesion.commit()
    return TokensSalida(access_token=acceso, refresh_token=renovacion, expira_en=vida)


def revocar_todos(sesion: Session, usuario_id: int, excepto_id: int | None = None) -> None:
    consulta = update(RefreshToken).where(
        RefreshToken.usuario_id == usuario_id, RefreshToken.revocado.is_(False)
    )
    if excepto_id is not None:
        consulta = consulta.where(RefreshToken.id != excepto_id)
    sesion.execute(consulta.values(revocado=True))


def renovar(sesion: Session, refresh_token: str) -> TokensSalida:
    """Rotación: el token usado se revoca y se entrega otro par.

    Si llega un token ya revocado (posible robo), se revocan todas las sesiones del usuario.
    """
    registro = sesion.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == S.hash_token(refresh_token))
    )
    if registro is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, SESION_INVALIDA)
    if registro.revocado:
        revocar_todos(sesion, registro.usuario_id)
        sesion.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, SESION_INVALIDA)
    if registro.expira <= S.ahora():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, SESION_INVALIDA)
    usuario = sesion.get(Usuario, registro.usuario_id)
    if usuario is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, SESION_INVALIDA)
    registro.revocado = True
    return emitir_tokens(sesion, usuario)


def cerrar_sesion(sesion: Session, refresh_token: str, todas: bool) -> None:
    """Revoca el token (o todas las sesiones de su dueño). No revela si el token existía."""
    registro = sesion.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == S.hash_token(refresh_token))
    )
    if registro is None:
        return
    if todas:
        revocar_todos(sesion, registro.usuario_id)
    else:
        registro.revocado = True
    sesion.commit()


# --- Recuperación de contraseña --------------------------------------------------------------


def solicitar_recuperacion(sesion: Session, email: str) -> tuple[Usuario, str] | None:
    """Si la cuenta existe, invalida los códigos anteriores y crea uno nuevo."""
    usuario = sesion.scalar(select(Usuario).where(Usuario.email == email))
    if usuario is None:
        return None
    sesion.execute(
        update(TokenCorreo)
        .where(
            TokenCorreo.usuario_id == usuario.id,
            TokenCorreo.tipo == TipoTokenCorreo.RECUPERACION,
            TokenCorreo.usado_en.is_(None),
        )
        .values(usado_en=S.ahora())
    )
    codigo = S.nuevo_codigo()
    sesion.add(
        TokenCorreo(
            usuario_id=usuario.id,
            tipo=TipoTokenCorreo.RECUPERACION,
            token_hash=S.hash_codigo(codigo, usuario.id),
            expira=S.ahora() + VIDA_RECUPERACION,
        )
    )
    sesion.commit()
    return usuario, codigo


def correo_recuperacion(usuario: Usuario, codigo: str) -> Correo:
    return Correo(
        para=usuario.email,
        asunto="Tu código para restablecer la contraseña de Taxodino",
        texto=(
            f"Hola, {usuario.nombre}:\n\n"
            f"Tu código es: {codigo}\n\n"
            "Escríbelo en la app. Vence en 15 minutos.\n"
            "Si no pediste cambiar tu contraseña, ignora este mensaje: tu cuenta sigue igual."
        ),
    )


def restablecer(sesion: Session, email: str, codigo: str, password_nueva: str) -> None:
    """Cambia la contraseña con el código.

    Máximo 5 intentos por código; al terminar cierra todas las sesiones.
    """
    usuario = sesion.scalar(select(Usuario).where(Usuario.email == email))
    registro = None
    if usuario is not None:
        registro = sesion.scalar(
            select(TokenCorreo)
            .where(
                TokenCorreo.usuario_id == usuario.id,
                TokenCorreo.tipo == TipoTokenCorreo.RECUPERACION,
                TokenCorreo.usado_en.is_(None),
                TokenCorreo.expira > S.ahora(),
            )
            .order_by(TokenCorreo.created_at.desc())
            .limit(1)
        )
    if usuario is None or registro is None or registro.intentos >= MAX_INTENTOS_CODIGO:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, CODIGO_INVALIDO)
    if not S.comparar_seguro(registro.token_hash, S.hash_codigo(codigo, usuario.id)):
        registro.intentos += 1
        sesion.commit()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, CODIGO_INVALIDO)
    registro.usado_en = S.ahora()
    usuario.password_hash = S.hashear_password(password_nueva)
    revocar_todos(sesion, usuario.id)
    sesion.commit()
