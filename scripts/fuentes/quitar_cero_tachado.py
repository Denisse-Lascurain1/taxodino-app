"""Genera Atkinson Hyperlegible con un cero sin diagonal (ADR-0020).

Atkinson Hyperlegible dibuja el cero con una diagonal («Ø») y no trae un glifo alternativo ni una
función OpenType para quitarla, así que no se puede desactivar desde el tema. Este script crea una
versión derivada (la licencia SIL OFL 1.1 lo permite y la fuente no declara un nombre reservado):

- Conserva el contorno exterior del cero.
- Reemplaza los dos huecos que deja la diagonal por el hueco de la «O» de la misma fuente, escalado
  al espacio interior del cero (así conserva el grosor del trazo y, en las cursivas, la inclinación).
- `zero.tf` (cifras tabulares) es un compuesto del cero: queda corregido también.
- Cambia el nombre de la familia a «Atkinson Hyperlegible Taxodino» para que se note que es derivada.

Uso (desde la raíz; fontTools solo hace falta para esto):
    py -3.12 -m pip install fonttools
    py -3.12 scripts/fuentes/quitar_cero_tachado.py

Lee las fuentes de mobile/node_modules/@expo-google-fonts/atkinson-hyperlegible y escribe
mobile/assets/fuentes/AtkinsonHyperlegibleTaxodino-<estilo>.ttf junto con su licencia.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

RAIZ = Path(__file__).resolve().parents[2]
ORIGEN = RAIZ / "mobile" / "node_modules" / "@expo-google-fonts" / "atkinson-hyperlegible"
DESTINO = RAIZ / "mobile" / "assets" / "fuentes"
FAMILIA = "Atkinson Hyperlegible Taxodino"
ESTILOS = {
    "400Regular": "Regular",
    "400Regular_Italic": "Italic",
    "700Bold": "Bold",
}  # los tres estilos que usa el tema (mobile/lib/tema.ts)


def contornos(glyph_set, nombre: str) -> list[list[tuple]]:
    """Operaciones de dibujo del glifo separadas por contorno."""
    pen = RecordingPen()
    glyph_set[nombre].draw(pen)
    resultado, actual = [], []
    for op in pen.value:
        actual.append(op)
        if op[0] in ("closePath", "endPath"):
            resultado.append(actual)
            actual = []
    return resultado


def limites(contorno: list[tuple]) -> tuple[float, float, float, float]:
    puntos = [p for _, args in contorno for p in args]
    xs, ys = [p[0] for p in puntos], [p[1] for p in puntos]
    return min(xs), min(ys), max(xs), max(ys)


def area(c: list[tuple]) -> float:
    x0, y0, x1, y1 = limites(c)
    return (x1 - x0) * (y1 - y0)


def reproducir(contorno: list[tuple], pen) -> None:
    for op, args in contorno:
        getattr(pen, op)(*args)


def quitar_diagonal(fuente: TTFont) -> None:
    glyph_set = fuente.getGlyphSet()
    cero = sorted(contornos(glyph_set, "zero"), key=area, reverse=True)
    letra_o = sorted(contornos(glyph_set, "O"), key=area, reverse=True)
    if len(cero) != 3 or len(letra_o) != 2:
        raise RuntimeError(f"Forma inesperada: cero con {len(cero)} contornos, O con {len(letra_o)}")
    exterior, huecos = cero[0], cero[1:]
    # Espacio interior del cero = unión de los dos huecos que deja la diagonal.
    lims = [limites(h) for h in huecos]
    ix0, iy0 = min(l[0] for l in lims), min(l[1] for l in lims)
    ix1, iy1 = max(l[2] for l in lims), max(l[3] for l in lims)
    hueco_o = letra_o[1]
    ox0, oy0, ox1, oy1 = limites(hueco_o)
    sx, sy = (ix1 - ix0) / (ox1 - ox0), (iy1 - iy0) / (oy1 - oy0)
    # Transformación afín que lleva el hueco de la O al espacio interior del cero.
    transformacion = (sx, 0, 0, sy, ix0 - ox0 * sx, iy0 - oy0 * sy)

    pen = TTGlyphPen(glyph_set)
    reproducir(exterior, pen)
    reproducir(hueco_o, TransformPen(pen, transformacion))
    glifo = pen.glyph()
    glifo.recalcBounds(fuente["glyf"])
    fuente["glyf"]["zero"] = glifo  # sin instrucciones de hinting propias: se dibuja sin ellas


def renombrar(fuente: TTFont, estilo: str) -> None:
    nombres = fuente["name"]
    completo = f"{FAMILIA} {estilo}"
    postscript = f"{FAMILIA.replace(' ', '')}-{estilo}"
    for registro in nombres.names:
        if registro.nameID in (1, 16):
            registro.string = FAMILIA
        elif registro.nameID == 4:
            registro.string = completo
        elif registro.nameID == 6:
            registro.string = postscript
        elif registro.nameID == 3:
            registro.string = f"{postscript}; derivada sin cero tachado"


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    for carpeta, estilo in ESTILOS.items():
        fuente = TTFont(ORIGEN / carpeta / f"AtkinsonHyperlegible_{carpeta}.ttf")
        quitar_diagonal(fuente)
        renombrar(fuente, estilo)
        salida = DESTINO / f"AtkinsonHyperlegibleTaxodino-{estilo}.ttf"
        fuente.save(salida)
        print(f"   {salida.relative_to(RAIZ)}")
    shutil.copy(ORIGEN / "LICENSE_FONT", DESTINO / "OFL-AtkinsonHyperlegible.txt")
    print("Listo. Licencia copiada en mobile/assets/fuentes/OFL-AtkinsonHyperlegible.txt")


if __name__ == "__main__":
    main()
