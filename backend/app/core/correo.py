"""Envío de correo (ADR-0012): consola en desarrollo, Brevo en producción.

Es la ÚNICA llamada a un servicio externo desde la API, y siempre se hace en segundo plano
(BackgroundTasks): la respuesta al cliente no espera ni depende de Brevo.
"""

import logging
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.config import obtener_configuracion

registro = logging.getLogger("taxodino.correo")
URL_BREVO = "https://api.brevo.com/v3/smtp/email"


@dataclass(frozen=True)
class Correo:
    para: str
    asunto: str
    texto: str


class EnviadorCorreo(Protocol):
    def enviar(self, correo: Correo) -> None: ...


class ConsolaEnviador:
    """Desarrollo: imprime el correo en la consola."""

    def enviar(self, correo: Correo) -> None:
        print(
            f"\n--- Correo (consola) ---\nPara: {correo.para}\n"
            f"Asunto: {correo.asunto}\n\n{correo.texto}\n"
        )


class BrevoEnviador:
    """Producción: API transaccional de Brevo (plan gratuito)."""

    def __init__(self, api_key: str, remitente: str, nombre_remitente: str) -> None:
        self._api_key = api_key
        self._remitente = {"email": remitente, "name": nombre_remitente}

    def enviar(self, correo: Correo) -> None:
        try:
            respuesta = httpx.post(
                URL_BREVO,
                headers={"api-key": self._api_key, "accept": "application/json"},
                json={
                    "sender": self._remitente,
                    "to": [{"email": correo.para}],
                    "subject": correo.asunto,
                    "textContent": correo.texto,
                },
                timeout=10.0,
            )
            respuesta.raise_for_status()
        except httpx.HTTPError:
            # Sin el destinatario ni el contenido en el log (datos personales).
            registro.exception("No se pudo enviar un correo con Brevo")


def obtener_enviador() -> EnviadorCorreo:
    """Dependencia de FastAPI; las pruebas la reemplazan por un enviador que guarda los correos."""
    config = obtener_configuracion()
    if config.email_proveedor == "brevo":
        return BrevoEnviador(
            config.email_api_key, config.email_remitente, config.email_remitente_nombre
        )
    return ConsolaEnviador()
