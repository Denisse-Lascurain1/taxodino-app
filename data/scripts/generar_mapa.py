"""Genera el mapa de países de la app desde Natural Earth (ADR-0016).

Uso (desde la raíz):  backend/.venv/Scripts/python data/scripts/generar_mapa.py

- Fuente: Natural Earth, Admin 0 Countries, escala 1:110m (dominio público), versión fija.
- Proyección Equal Earth (conserva áreas y se ve natural) y simplificación Douglas-Peucker.
- Salida: mobile/assets/mapa/paises.json con un trazo SVG por país y su código ISO, que la app
  dibuja con react-native-svg (funciona en Expo Go y sin conexión).
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cliente_http import RAIZ, ClienteHTTP  # noqa: E402

VERSION_NATURAL_EARTH = "v5.1.2"
URL = (
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
    f"{VERSION_NATURAL_EARTH}/geojson/ne_110m_admin_0_countries.geojson"
)
SALIDA = RAIZ / "mobile" / "assets" / "mapa" / "paises.json"

ANCHO = 1000.0  # ancho del viewBox; el alto sale de la proyección
TOLERANCIA = 0.6  # en unidades del viewBox
DECIMALES = 1

# Constantes de Equal Earth (Šavrič, Patterson y Jenny, 2018).
A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
M = math.sqrt(3) / 2
X_MAX = 2 * math.sqrt(3) * math.pi / (3 * A1)  # x en lon = ±180°, lat = 0
TH_MAX = math.asin(M)  # θ en lat = 90°
Y_MAX = A4 * TH_MAX**9 + A3 * TH_MAX**7 + A2 * TH_MAX**3 + A1 * TH_MAX
ALTO = ANCHO * Y_MAX / X_MAX


def equal_earth(lon: float, lat: float) -> tuple[float, float]:
    """Proyecta (lon, lat) en grados a coordenadas del viewBox (origen arriba a la izquierda)."""
    lam, phi = math.radians(lon), math.radians(lat)
    th = math.asin(M * math.sin(phi))
    x = 2 * math.sqrt(3) * lam * math.cos(th) / (3 * (9 * A4 * th**8 + 7 * A3 * th**6 + 3 * A2 * th**2 + A1))
    y = A4 * th**9 + A3 * th**7 + A2 * th**3 + A1 * th
    escala = ANCHO / (2 * X_MAX)
    return (x + X_MAX) * escala, (Y_MAX - y) * escala


def distancia_a_segmento(p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    if dx == dy == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def simplificar(puntos: list[tuple[float, float]], tolerancia: float) -> list[tuple[float, float]]:
    """Douglas-Peucker (iterativo, para no agotar la pila con contornos largos)."""
    if len(puntos) < 3:
        return list(puntos)
    conservar = [False] * len(puntos)
    conservar[0] = conservar[-1] = True
    pila = [(0, len(puntos) - 1)]
    while pila:
        inicio, fin = pila.pop()
        maxima, indice = 0.0, -1
        for i in range(inicio + 1, fin):
            d = distancia_a_segmento(puntos[i], puntos[inicio], puntos[fin])
            if d > maxima:
                maxima, indice = d, i
        if maxima > tolerancia:
            conservar[indice] = True
            pila += [(inicio, indice), (indice, fin)]
    return [p for p, c in zip(puntos, conservar, strict=True) if c]


def anillo_a_trazo(anillo: list[list[float]], tolerancia: float = TOLERANCIA) -> str:
    """Un anillo GeoJSON (lon, lat) a un subtrazo SVG 'M…L…Z'; vacío si queda degenerado."""
    proyectados = [equal_earth(lon, lat) for lon, lat in anillo]
    simples = simplificar(proyectados, tolerancia)
    if len(simples) < 4:  # 3 puntos distintos + cierre
        return ""
    texto = [f"{x:.{DECIMALES}f},{y:.{DECIMALES}f}" for x, y in simples[:-1]]
    return "M" + "L".join(texto) + "Z"


def geometria_a_trazo(geometria: dict) -> str:
    poligonos = [geometria["coordinates"]] if geometria["type"] == "Polygon" else geometria["coordinates"]
    return "".join(anillo_a_trazo(anillo) for poligono in poligonos for anillo in poligono)


def iso_de(propiedades: dict) -> str | None:
    """Código ISO de dos letras. Natural Earth pone -99 en ISO_A2 para Francia y Noruega:
    ISO_A2_EH sí lo tiene. Territorios sin código (Chipre del Norte, Somalilandia) quedan sin ISO."""
    for clave in ("ISO_A2_EH", "ISO_A2"):
        valor = propiedades.get(clave)
        if valor and valor != "-99":
            return valor
    return None


def nombres_del_catalogo() -> dict[str, str]:
    """iso → nombre en español del catálogo (data/clean/paises.csv), para que coincidan."""
    import csv

    archivo = RAIZ / "data" / "clean" / "paises.csv"
    with archivo.open(encoding="utf-8", newline="") as f:
        return {r["iso"]: r["nombre"] for r in csv.DictReader(f)}


def main() -> None:
    with ClienteHTTP() as c:
        geo = c.obtener_json("natural_earth", URL)
    nombres = nombres_del_catalogo()
    paises = []
    for f in geo["features"]:
        p = f["properties"]
        trazo = geometria_a_trazo(f["geometry"])
        if not trazo:
            continue
        iso = iso_de(p)
        paises.append(
            {
                "iso": iso,
                "nombre": nombres.get(iso or "", p.get("NAME_ES") or p["NAME"]),
                "d": trazo,
            }
        )
    paises.sort(key=lambda x: x["nombre"])
    salida = {
        "viewBox": f"0 0 {ANCHO:.0f} {ALTO:.0f}",
        "proyeccion": "Equal Earth",
        "fuente": "Natural Earth, Admin 0 Countries 1:110m "
        f"({VERSION_NATURAL_EARTH}), dominio público — naturalearthdata.com",
        "paises": paises,
    }
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(salida, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tamano = SALIDA.stat().st_size / 1024
    print(f"{len(paises)} países, {tamano:.0f} KB → {SALIDA}")


if __name__ == "__main__":
    main()
