"""Pruebas sin base de datos: arranque seguro, validaciones, límite de intentos e IP del cliente."""

import pytest
from pydantic import ValidationError
from starlette.requests import Request

from app.core import seguridad as S
from app.core.config import Configuracion, obtener_configuracion, validar_configuracion
from app.core.limite import Limitador, Regla, ip_cliente
from app.schemas.auth import RegistroEntrada


def config(**valores: str) -> Configuracion:
    return Configuracion.model_validate(valores)


# --- Arranque ---------------------------------------------------------------------------------


@pytest.mark.parametrize("secreto", ["", "corto", "x" * 31])
def test_no_arranca_sin_jwt_secret_suficiente(secreto: str) -> None:
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        validar_configuracion(config(JWT_SECRET=secreto))


def test_arranca_con_jwt_secret_de_32_caracteres() -> None:
    validar_configuracion(config(JWT_SECRET="x" * 32))


def test_crear_app_falla_si_el_secreto_es_corto(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.main import crear_app

    monkeypatch.setenv("JWT_SECRET", "corto")
    obtener_configuracion.cache_clear()
    try:
        with pytest.raises(RuntimeError, match="JWT_SECRET"):
            crear_app()
    finally:
        monkeypatch.undo()
        obtener_configuracion.cache_clear()


def test_mensaje_de_error_no_muestra_el_secreto() -> None:
    with pytest.raises(RuntimeError) as error:
        validar_configuracion(config(JWT_SECRET="mi-secreto-corto"))
    assert "mi-secreto-corto" not in str(error.value)


def test_brevo_requiere_api_key() -> None:
    with pytest.raises(RuntimeError, match="EMAIL_API_KEY"):
        validar_configuracion(config(JWT_SECRET="x" * 32, EMAIL_PROVEEDOR="brevo"))


# --- Contraseña y nombre de usuario -----------------------------------------------------------


def registro(**cambios: str) -> RegistroEntrada:
    datos = {"nombre": "Ana", "username": "ana", "email": "ana@ejemplo.com", "password": "a" * 8}
    return RegistroEntrada(**(datos | cambios))


@pytest.mark.parametrize("password", ["a" * 8, "a" * 64, "ñ" * 36])  # 36 ñ = 72 bytes
def test_password_valida(password: str) -> None:
    assert registro(password=password).password == password


@pytest.mark.parametrize(
    "password",
    [
        "a" * 7,  # menos de 8
        "a" * 65,  # más de 64 caracteres
        "ñ" * 37,  # 37 caracteres pero 74 bytes: pasa el límite de bcrypt
        "🦖" * 19,  # 19 caracteres, 76 bytes
    ],
)
def test_password_invalida(password: str) -> None:
    with pytest.raises(ValidationError):
        registro(password=password)


def test_username_se_normaliza_a_minusculas() -> None:
    assert registro(username="Ana.Rex_1").username == "ana.rex_1"


@pytest.mark.parametrize("username", ["ab", "a" * 21, "ana maria", "ana-maria", "ñandú"])
def test_username_invalido(username: str) -> None:
    with pytest.raises(ValidationError):
        registro(username=username)


def test_email_se_normaliza() -> None:
    assert registro(email="Ana@Ejemplo.COM").email == "ana@ejemplo.com"


# --- Seguridad --------------------------------------------------------------------------------


def test_hash_falso_usa_el_mismo_costo_que_los_reales() -> None:
    costo = obtener_configuracion().bcrypt_costo
    assert S.hash_falso().startswith(f"$2b${costo:02d}$")
    assert S.hashear_password("dinosaurio123").startswith(f"$2b${costo:02d}$")


def test_token_de_acceso_ida_y_vuelta() -> None:
    token, vida = S.crear_token_acceso(7, "usuario")
    assert S.leer_token_acceso(token) == 7
    assert vida == obtener_configuracion().jwt_access_min * 60


def test_token_alterado_es_invalido() -> None:
    token, _ = S.crear_token_acceso(7, "usuario")
    with pytest.raises(S.TokenInvalido):
        S.leer_token_acceso(token[:-2] + ("aa" if token[-2:] != "aa" else "bb"))


def test_codigo_de_recuperacion() -> None:
    codigo = S.nuevo_codigo()
    assert len(codigo) == 6 and codigo.isdigit()
    assert S.hash_codigo(codigo, 1) != S.hash_codigo(codigo, 2)


# --- Límite de intentos e IP ------------------------------------------------------------------


def test_limitador_bloquea_al_superar_el_maximo() -> None:
    limitador = Limitador()
    regla = Regla(3, 60)
    for _ in range(3):
        limitador.comprobar("clave", regla)
    with pytest.raises(Exception) as error:
        limitador.comprobar("clave", regla)
    assert error.value.status_code == 429
    assert int(error.value.headers["Retry-After"]) > 0
    limitador.comprobar("otra-clave", regla)  # las claves son independientes


def peticion(xff: str | None, ip: str = "10.0.0.5") -> Request:
    cabeceras = [(b"x-forwarded-for", xff.encode())] if xff else []
    return Request({"type": "http", "headers": cabeceras, "client": (ip, 1234)})


def test_sin_proxies_se_ignora_x_forwarded_for(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROXIES_CONFIABLES", "0")
    obtener_configuracion.cache_clear()
    try:
        assert ip_cliente(peticion("1.2.3.4")) == "10.0.0.5"
    finally:
        monkeypatch.undo()
        obtener_configuracion.cache_clear()


def test_con_un_proxy_se_usa_la_ultima_direccion(monkeypatch: pytest.MonkeyPatch) -> None:
    # Render agrega la IP real al FINAL; lo que escriba el cliente queda a la izquierda.
    monkeypatch.setenv("PROXIES_CONFIABLES", "1")
    obtener_configuracion.cache_clear()
    try:
        assert ip_cliente(peticion("1.2.3.4, 203.0.113.9")) == "203.0.113.9"
        assert ip_cliente(peticion("203.0.113.9")) == "203.0.113.9"
        assert ip_cliente(peticion(None)) == "10.0.0.5"
    finally:
        monkeypatch.undo()
        obtener_configuracion.cache_clear()


# --- Texto de búsqueda por especie (seed) -----------------------------------------------------


def test_texto_busqueda_incluye_abreviatura() -> None:
    from scripts.seed import separar_especies, texto_busqueda

    especies = separar_especies("Tyrannosaurus mcraeensis; Tyrannosaurus rex")
    assert especies == ["Tyrannosaurus mcraeensis", "Tyrannosaurus rex"]
    assert texto_busqueda(especies) == (
        "Tyrannosaurus mcraeensis, T. mcraeensis, Tyrannosaurus rex, T. rex"
    )
    assert texto_busqueda([]) is None
    assert separar_especies(None) == [] and separar_especies("") == []
