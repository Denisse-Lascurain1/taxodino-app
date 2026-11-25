"""Cliente HTTP compartido por los scripts de carga de Taxodino.

- Envía el User-Agent de Taxodino (USER_AGENT del .env, con correo real: lo exige Wikimedia).
- Respeta un intervalo mínimo entre peticiones a cada servicio y el encabezado Retry-After.
- Reintenta con espera exponencial ante 429 y 5xx (máximo 5 intentos).
- Guarda cada respuesta en data/cache/<servicio>/<hash>.json para no repetir consultas.

Nunca se usa desde las rutas de la API: solo desde scripts de carga y actualización.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

import httpx

RAIZ = Path(__file__).resolve().parents[2]
DIR_CACHE = RAIZ / "data" / "cache"

# Intervalo mínimo (segundos) entre peticiones a cada servicio.
INTERVALO_MINIMO = 1.0
MAX_INTENTOS = 5


def leer_user_agent() -> str:
    """Lee USER_AGENT del entorno o del .env de la raíz. Falla si no trae un correo."""
    valor = os.environ.get("USER_AGENT", "")
    archivo = RAIZ / ".env"
    if not valor and archivo.exists():
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            if linea.strip().startswith("USER_AGENT="):
                valor = linea.split("=", 1)[1].strip().strip('"').strip("'")
    if "@" not in valor or "<tu-correo>" in valor:
        raise RuntimeError("USER_AGENT debe incluir un correo real de contacto (ver .env.example).")
    return valor


class ClienteHTTP:
    """Cliente con caché en disco, límite de velocidad y reintentos."""

    def __init__(self, dir_cache: Path = DIR_CACHE, user_agent: str | None = None) -> None:
        self.dir_cache = dir_cache
        self._http = httpx.Client(
            headers={"User-Agent": user_agent or leer_user_agent(), "Accept": "application/json"},
            # Lectura larga: la descarga de ocurrencias de PBDB es grande.
            timeout=httpx.Timeout(300.0, connect=20.0),
            follow_redirects=True,
        )
        self._ultima: dict[str, float] = {}
        self.peticiones_red = 0
        self.aciertos_cache = 0

    def cerrar(self) -> None:
        self._http.close()

    def __enter__(self) -> ClienteHTTP:
        return self

    def __exit__(self, *_: object) -> None:
        self.cerrar()

    @staticmethod
    def clave(metodo: str, url: str, params: dict[str, Any] | None, datos: dict[str, Any] | None) -> str:
        """Huella estable de la petición, para el nombre del archivo de caché."""
        crudo = json.dumps([metodo, url, params or {}, datos or {}], sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(crudo.encode("utf-8")).hexdigest()

    def _esperar_turno(self, servicio: str) -> None:
        transcurrido = time.monotonic() - self._ultima.get(servicio, 0.0)
        if transcurrido < INTERVALO_MINIMO:
            time.sleep(INTERVALO_MINIMO - transcurrido)
        self._ultima[servicio] = time.monotonic()

    def obtener_json(
        self,
        servicio: str,
        url: str,
        params: dict[str, Any] | None = None,
        datos: dict[str, Any] | None = None,
    ) -> Any:
        """GET (o POST si hay `datos`) que devuelve JSON, usando la caché si existe.

        Devuelve None si el recurso no existe (404).
        """
        metodo = "POST" if datos else "GET"
        archivo = self.dir_cache / servicio / f"{self.clave(metodo, url, params, datos)}.json"
        if archivo.exists():
            self.aciertos_cache += 1
            return json.loads(archivo.read_text(encoding="utf-8"))["respuesta"]

        for intento in range(1, MAX_INTENTOS + 1):
            self._esperar_turno(servicio)
            try:
                r = self._http.request(metodo, url, params=params, data=datos)
            except httpx.TransportError:
                if intento == MAX_INTENTOS:
                    raise
                time.sleep(2**intento)
                continue
            self.peticiones_red += 1
            if r.status_code == 404:
                respuesta = None
                break
            if r.status_code == 429 or r.status_code >= 500:
                if intento == MAX_INTENTOS:
                    r.raise_for_status()
                espera = r.headers.get("Retry-After")
                time.sleep(float(espera) if espera and espera.isdigit() else 2**intento)
                continue
            r.raise_for_status()
            respuesta = r.json()
            break

        archivo.parent.mkdir(parents=True, exist_ok=True)
        contenido = {"url": url, "params": params, "datos": datos, "respuesta": respuesta}
        archivo.write_text(json.dumps(contenido, ensure_ascii=False), encoding="utf-8")
        return respuesta
