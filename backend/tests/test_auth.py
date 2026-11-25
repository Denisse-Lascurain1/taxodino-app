"""Pruebas de /v1/auth: registro, sesión, renovación, verificación y recuperación."""

import re
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core import seguridad as S
from app.models import RefreshToken, TokenCorreo, Usuario
from tests.conftest import PASSWORD, Buzon, cabecera, iniciar_sesion, registrar

pytestmark = pytest.mark.db


# --- Registro ---------------------------------------------------------------------------------


def test_registro_crea_cuenta_y_envia_verificacion(cliente: TestClient, buzon: Buzon) -> None:
    respuesta = cliente.post(
        "/v1/auth/registro",
        json={
            "nombre": "Ana",
            "username": "Ana.Rex",
            "email": "Ana@Ejemplo.com",
            "password": PASSWORD,
        },
    )
    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["username"] == "ana.rex" and datos["email"] == "ana@ejemplo.com"
    assert datos["email_verificado"] is False
    assert "password" not in respuesta.text and "hash" not in respuesta.text
    correo = buzon.ultimo("ana@ejemplo.com")
    assert correo is not None and "/v1/auth/verificar-correo?token=" in correo.texto


@pytest.mark.parametrize(
    "cambio",
    [{"username": "ana"}, {"email": "ana@ejemplo.com"}, {"username": "ANA"}],
)
def test_registro_duplicado(cliente: TestClient, cambio: dict) -> None:
    registrar(cliente, "ana")
    datos = {
        "nombre": "Otra",
        "username": "otra",
        "email": "otra@ejemplo.com",
        "password": PASSWORD,
    }
    respuesta = cliente.post("/v1/auth/registro", json=datos | cambio)
    assert respuesta.status_code == 409
    assert respuesta.json() == {"detalle": "El nombre de usuario o el correo ya están en uso."}


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("username", "ana maria"),
        ("username", "ab"),
        ("email", "no-es-correo"),
        ("password", "corta1"),
        ("password", "a" * 65),
        ("password", "ñ" * 37),  # 74 bytes: más que el límite de bcrypt
    ],
)
def test_registro_datos_invalidos(cliente: TestClient, campo: str, valor: str) -> None:
    datos = {"nombre": "Ana", "username": "ana", "email": "ana@ejemplo.com", "password": PASSWORD}
    respuesta = cliente.post("/v1/auth/registro", json=datos | {campo: valor})
    assert respuesta.status_code == 422
    cuerpo = respuesta.json()
    assert cuerpo["detalle"] == "Datos inválidos."
    assert cuerpo["errores"][0]["campo"] == campo
    # El valor enviado nunca se devuelve (podría ser una contraseña).
    assert valor not in respuesta.text


def test_registro_rechaza_campos_desconocidos(cliente: TestClient) -> None:
    datos = {
        "nombre": "A",
        "username": "ana",
        "email": "a@e.com",
        "password": PASSWORD,
        "rol": "admin",
    }
    assert cliente.post("/v1/auth/registro", json=datos).status_code == 422


# --- Inicio de sesión -------------------------------------------------------------------------


@pytest.mark.parametrize("identificador", ["ana", "ANA", "ana@ejemplo.com", "Ana@Ejemplo.com"])
def test_login_con_usuario_o_correo(cliente: TestClient, identificador: str) -> None:
    registrar(cliente, "ana")
    tokens = iniciar_sesion(cliente, identificador)
    assert tokens["token_type"] == "bearer" and tokens["expira_en"] == 15 * 60
    assert cliente.get("/v1/perfil", headers=cabecera(tokens)).json()["username"] == "ana"


def test_login_fallido_tiene_el_mismo_mensaje(cliente: TestClient) -> None:
    registrar(cliente, "ana")
    mala = cliente.post("/v1/auth/login", json={"identificador": "ana", "password": "incorrecta"})
    inexistente = cliente.post(
        "/v1/auth/login", json={"identificador": "nadie", "password": "incorrecta"}
    )
    assert mala.status_code == inexistente.status_code == 401
    assert mala.json() == inexistente.json() == {"detalle": "Credenciales inválidas."}


def test_login_inexistente_verifica_contra_hash_falso(
    cliente: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Mismo trabajo de bcrypt exista o no la cuenta: el tiempo no revela qué usuarios existen."""
    hashes_usados = []
    original = S.verificar_password

    def espiar(password: str, password_hash: str) -> bool:
        hashes_usados.append(password_hash)
        return original(password, password_hash)

    monkeypatch.setattr(S, "verificar_password", espiar)
    cliente.post("/v1/auth/login", json={"identificador": "nadie", "password": "loquesea12"})
    assert hashes_usados == [S.hash_falso()]


def test_login_sin_datos(cliente: TestClient) -> None:
    assert cliente.post("/v1/auth/login", json={"identificador": "ana"}).status_code == 422


# --- Límite de intentos -----------------------------------------------------------------------


def test_limite_por_cuenta_tras_5_fallos(cliente: TestClient) -> None:
    registrar(cliente, "ana")
    for _ in range(5):
        r = cliente.post("/v1/auth/login", json={"identificador": "ana", "password": "incorrecta"})
        assert r.status_code == 401
    # Bloqueada incluso con la contraseña correcta.
    r = cliente.post("/v1/auth/login", json={"identificador": "ana", "password": PASSWORD})
    assert r.status_code == 429
    assert int(r.headers["Retry-After"]) > 0
    assert r.json() == {"detalle": "Demasiados intentos. Intenta de nuevo más tarde."}


def test_limite_por_ip(cliente: TestClient) -> None:
    for i in range(20):
        r = cliente.post("/v1/auth/login", json={"identificador": f"u{i}", "password": "x" * 8})
        assert r.status_code == 401
    r = cliente.post("/v1/auth/login", json={"identificador": "otro", "password": "x" * 8})
    assert r.status_code == 429


def test_x_forwarded_for_falso_no_salta_el_limite(cliente: TestClient) -> None:
    """Sin proxies de confianza (local), el encabezado del cliente se ignora."""
    for i in range(20):
        cliente.post(
            "/v1/auth/login",
            json={"identificador": f"u{i}", "password": "x" * 8},
            headers={"X-Forwarded-For": f"198.51.100.{i}"},
        )
    r = cliente.post(
        "/v1/auth/login",
        json={"identificador": "otro", "password": "x" * 8},
        headers={"X-Forwarded-For": "198.51.100.200"},
    )
    assert r.status_code == 429


def test_x_forwarded_for_falso_detras_de_render(
    cliente: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Con 1 proxy (Render), cuenta la IP que agrega el proxy al final.

    La que inventa el cliente (a la izquierda) se ignora.
    """
    from app.core.config import obtener_configuracion

    monkeypatch.setenv("PROXIES_CONFIABLES", "1")
    obtener_configuracion.cache_clear()
    try:
        for i in range(20):
            cliente.post(
                "/v1/auth/login",
                json={"identificador": f"u{i}", "password": "x" * 8},
                headers={"X-Forwarded-For": f"198.51.100.{i}, 203.0.113.9"},
            )
        # Otra IP falsa a la izquierda, misma IP real: bloqueado.
        bloqueado = cliente.post(
            "/v1/auth/login",
            json={"identificador": "otro", "password": "x" * 8},
            headers={"X-Forwarded-For": "192.0.2.77, 203.0.113.9"},
        )
        assert bloqueado.status_code == 429
        # Otra IP real (otro cliente): no está bloqueado.
        libre = cliente.post(
            "/v1/auth/login",
            json={"identificador": "otro", "password": "x" * 8},
            headers={"X-Forwarded-For": "203.0.113.10"},
        )
        assert libre.status_code == 401
    finally:
        monkeypatch.undo()
        obtener_configuracion.cache_clear()


def test_limite_de_registro_por_ip(cliente: TestClient) -> None:
    for i in range(5):
        registrar(cliente, f"usuario{i}")
    r = cliente.post(
        "/v1/auth/registro",
        json={"nombre": "X", "username": "sexto", "email": "sexto@e.com", "password": PASSWORD},
    )
    assert r.status_code == 429


# --- Tokens -----------------------------------------------------------------------------------


def test_sin_token_o_token_invalido(cliente: TestClient) -> None:
    assert cliente.get("/v1/perfil").status_code == 401
    r = cliente.get("/v1/perfil", headers={"Authorization": "Bearer no.es.valido"})
    assert r.status_code == 401
    assert r.headers["WWW-Authenticate"] == "Bearer"


def test_renovar_rota_el_token(cliente: TestClient, ana: dict) -> None:
    viejo = ana["tokens"]["refresh_token"]
    r = cliente.post("/v1/auth/renovar", json={"refresh_token": viejo})
    assert r.status_code == 200
    nuevo = r.json()
    assert nuevo["refresh_token"] != viejo
    assert cliente.get("/v1/perfil", headers=cabecera(nuevo)).status_code == 200


def test_reusar_un_token_revocado_cierra_todas_las_sesiones(cliente: TestClient, ana: dict) -> None:
    viejo = ana["tokens"]["refresh_token"]
    nuevo = cliente.post("/v1/auth/renovar", json={"refresh_token": viejo}).json()
    # Alguien reutiliza el token viejo (posible robo): falla y se revoca también el nuevo.
    assert cliente.post("/v1/auth/renovar", json={"refresh_token": viejo}).status_code == 401
    r = cliente.post("/v1/auth/renovar", json={"refresh_token": nuevo["refresh_token"]})
    assert r.status_code == 401


def test_renovar_token_vencido_o_desconocido(
    cliente: TestClient, ana: dict, sesion: Session
) -> None:
    assert cliente.post("/v1/auth/renovar", json={"refresh_token": "x" * 40}).status_code == 401
    sesion.execute(update(RefreshToken).values(expira=S.ahora() - timedelta(seconds=1)))
    sesion.commit()
    r = cliente.post("/v1/auth/renovar", json={"refresh_token": ana["tokens"]["refresh_token"]})
    assert r.status_code == 401


def test_cerrar_sesion(cliente: TestClient, ana: dict) -> None:
    refresh = ana["tokens"]["refresh_token"]
    assert (
        cliente.post("/v1/auth/cerrar-sesion", json={"refresh_token": refresh}).status_code == 204
    )
    assert cliente.post("/v1/auth/renovar", json={"refresh_token": refresh}).status_code == 401
    # Cerrar con un token desconocido no revela nada.
    r = cliente.post("/v1/auth/cerrar-sesion", json={"refresh_token": "y" * 40})
    assert r.status_code == 204


def test_cerrar_todas_las_sesiones(cliente: TestClient, ana: dict) -> None:
    otro = iniciar_sesion(cliente, "ana")
    r = cliente.post(
        "/v1/auth/cerrar-sesion",
        json={"refresh_token": ana["tokens"]["refresh_token"], "todas": True},
    )
    assert r.status_code == 204
    assert (
        cliente.post("/v1/auth/renovar", json={"refresh_token": otro["refresh_token"]}).status_code
        == 401
    )


# --- Verificación de correo -------------------------------------------------------------------


def enlace(buzon: Buzon, para: str) -> str:
    return re.search(r"token=(\S+)", buzon.ultimo(para).texto).group(1)


def test_verificar_correo(cliente: TestClient, buzon: Buzon, sesion: Session) -> None:
    registrar(cliente, "ana")
    token = enlace(buzon, "ana@ejemplo.com")
    r = cliente.get("/v1/auth/verificar-correo", params={"token": token})
    assert r.status_code == 200 and "Correo verificado" in r.text
    assert sesion.scalar(select(Usuario.email_verificado).where(Usuario.username == "ana")) is True
    # El enlace es de un solo uso.
    assert cliente.get("/v1/auth/verificar-correo", params={"token": token}).status_code == 400


def test_verificar_correo_invalido_o_vencido(
    cliente: TestClient, buzon: Buzon, sesion: Session
) -> None:
    registrar(cliente, "ana")
    assert cliente.get("/v1/auth/verificar-correo", params={"token": "z" * 40}).status_code == 400
    sesion.execute(update(TokenCorreo).values(expira=S.ahora() - timedelta(seconds=1)))
    sesion.commit()
    token = enlace(buzon, "ana@ejemplo.com")
    assert cliente.get("/v1/auth/verificar-correo", params={"token": token}).status_code == 400


def test_reenviar_verificacion(cliente: TestClient, ana: dict, buzon: Buzon) -> None:
    antes = len(buzon.correos)
    r = cliente.post("/v1/auth/reenviar-verificacion", headers=ana["headers"])
    assert r.status_code == 202
    assert len(buzon.correos) == antes + 1
    assert cliente.post("/v1/auth/reenviar-verificacion").status_code == 401


def test_correo_sin_verificar_puede_usar_la_app(cliente: TestClient, ana: dict, ids: dict) -> None:
    """Decisión documentada en ADR-0012: solo se muestra un aviso."""
    perfil = cliente.get("/v1/perfil", headers=ana["headers"]).json()
    assert perfil["email_verificado"] is False
    r = cliente.put(f"/v1/favoritos/{ids['Triceratops']}", headers=ana["headers"])
    assert r.status_code == 204


# --- Recuperación de contraseña ---------------------------------------------------------------


def codigo(buzon: Buzon, para: str) -> str:
    return re.search(r"Tu código es: (\d{6})", buzon.ultimo(para).texto).group(1)


def test_recuperar_no_revela_si_el_correo_existe(cliente: TestClient, buzon: Buzon) -> None:
    registrar(cliente, "ana")
    existe = cliente.post("/v1/auth/recuperar", json={"email": "ana@ejemplo.com"})
    no_existe = cliente.post("/v1/auth/recuperar", json={"email": "nadie@ejemplo.com"})
    assert existe.status_code == no_existe.status_code == 202
    assert existe.json() == no_existe.json()
    assert buzon.ultimo("ana@ejemplo.com").asunto.startswith("Tu código")
    assert buzon.ultimo("nadie@ejemplo.com") is None


def test_restablecer_con_codigo(cliente: TestClient, ana: dict, buzon: Buzon) -> None:
    cliente.post("/v1/auth/recuperar", json={"email": "ana@ejemplo.com"})
    r = cliente.post(
        "/v1/auth/restablecer",
        json={
            "email": "ana@ejemplo.com",
            "codigo": codigo(buzon, "ana@ejemplo.com"),
            "password_nueva": "nueva-clave-1",
        },
    )
    assert r.status_code == 204
    iniciar_sesion(cliente, "ana", "nueva-clave-1")
    # Las sesiones anteriores quedan cerradas.
    r = cliente.post("/v1/auth/renovar", json={"refresh_token": ana["tokens"]["refresh_token"]})
    assert r.status_code == 401


def test_codigo_incorrecto_y_maximo_de_intentos(
    cliente: TestClient, ana: dict, buzon: Buzon
) -> None:
    cliente.post("/v1/auth/recuperar", json={"email": "ana@ejemplo.com"})
    correcto = codigo(buzon, "ana@ejemplo.com")
    incorrecto = "000000" if correcto != "000000" else "111111"
    datos = {"email": "ana@ejemplo.com", "password_nueva": "nueva-clave-1"}
    for _ in range(5):
        r = cliente.post("/v1/auth/restablecer", json=datos | {"codigo": incorrecto})
        assert r.status_code == 400
        assert r.json() == {"detalle": "Código inválido o vencido."}
    # Tras 5 intentos fallidos, ni el código correcto sirve.
    assert (
        cliente.post("/v1/auth/restablecer", json=datos | {"codigo": correcto}).status_code == 400
    )


def test_codigo_de_un_solo_uso_y_formato(cliente: TestClient, ana: dict, buzon: Buzon) -> None:
    cliente.post("/v1/auth/recuperar", json={"email": "ana@ejemplo.com"})
    datos = {
        "email": "ana@ejemplo.com",
        "codigo": codigo(buzon, "ana@ejemplo.com"),
        "password_nueva": "nueva-clave-1",
    }
    assert cliente.post("/v1/auth/restablecer", json=datos).status_code == 204
    assert cliente.post("/v1/auth/restablecer", json=datos).status_code == 400
    assert (
        cliente.post("/v1/auth/restablecer", json=datos | {"codigo": "12ab56"}).status_code == 422
    )
