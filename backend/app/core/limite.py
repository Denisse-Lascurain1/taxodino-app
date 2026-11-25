"""Límite de intentos en memoria (ADR-0011).

Ventana deslizante por clave (p. ej. "login-ip:1.2.3.4"). Vive en la memoria del proceso: se
reinicia cuando Render duerme o reinicia el servidor, y con varias instancias habría que moverlo
a la base.
"""

import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass

from fastapi import HTTPException, Request, status

from app.core.config import obtener_configuracion


@dataclass(frozen=True)
class Regla:
    maximo: int
    ventana_seg: int


LOGIN_POR_IP = Regla(20, 15 * 60)
LOGIN_POR_CUENTA = Regla(5, 15 * 60)  # solo cuenta los intentos fallidos
REGISTRO_POR_IP = Regla(5, 60 * 60)
RECUPERAR_POR_CORREO = Regla(3, 60 * 60)
RECUPERAR_POR_IP = Regla(10, 60 * 60)
REENVIAR_VERIFICACION = Regla(3, 60 * 60)
INTERACCIONES_POR_USUARIO = Regla(120, 60)


class Limitador:
    def __init__(self) -> None:
        self._eventos: dict[str, deque[float]] = defaultdict(deque)
        self._candado = threading.Lock()

    def _limpiar(self, clave: str, regla: Regla, momento: float) -> deque[float]:
        cola = self._eventos[clave]
        while cola and cola[0] <= momento - regla.ventana_seg:
            cola.popleft()
        return cola

    def espera(self, clave: str, regla: Regla) -> int:
        """Segundos que faltan para poder intentar de nuevo (0 si se puede ya)."""
        momento = time.monotonic()
        with self._candado:
            cola = self._limpiar(clave, regla, momento)
            if len(cola) < regla.maximo:
                return 0
            return max(1, int(cola[0] + regla.ventana_seg - momento) + 1)

    def registrar(self, clave: str, regla: Regla) -> None:
        momento = time.monotonic()
        with self._candado:
            self._limpiar(clave, regla, momento).append(momento)

    def comprobar(self, clave: str, regla: Regla, registrar: bool = True) -> None:
        """Lanza 429 si se superó el límite; si no, registra el intento (salvo registrar=False)."""
        segundos = self.espera(clave, regla)
        if segundos:
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "Demasiados intentos. Intenta de nuevo más tarde.",
                headers={"Retry-After": str(segundos)},
            )
        if registrar:
            self.registrar(clave, regla)

    def reiniciar(self) -> None:
        with self._candado:
            self._eventos.clear()


limitador = Limitador()


def ip_cliente(request: Request) -> str:
    """IP real del cliente.

    Con PROXIES_CONFIABLES = N, se toma la N-ésima dirección contando desde el FINAL de
    X-Forwarded-For: esas las agregan los proxies de confianza (Render agrega la del cliente al
    final), mientras que lo que el cliente escriba en el encabezado queda a la izquierda y se
    ignora. Con 0 (desarrollo), el encabezado se ignora por completo.
    """
    n = obtener_configuracion().proxies_confiables
    if n > 0:
        cabecera = request.headers.get("x-forwarded-for", "")
        direcciones = [d.strip() for d in cabecera.split(",") if d.strip()]
        if len(direcciones) >= n:
            return direcciones[-n]
    return request.client.host if request.client else "desconocida"
