"""Genera las siluetas SVG propias de Taxodino, una por grupo (más una genérica).

Se usan en la app cuando un dinosaurio no tiene imagen con licencia libre en Commons.
Son dibujos originales del proyecto (licencia MIT), hechos con formas simples; no copian
ninguna ilustración de terceros.

Uso (desde la raíz):  python data/scripts/generar_siluetas.py
"""

import json
from pathlib import Path

DESTINO = Path(__file__).resolve().parents[2] / "mobile" / "assets" / "siluetas"
COLOR = "#3F5E4E"
SUELO = 130


def pierna(x: float, ancho: float = 14, alto: float = 36) -> str:
    """Pierna recta de cuadrúpedo, apoyada en el suelo."""
    y = SUELO - alto
    return f'<rect x="{x}" y="{y}" width="{ancho}" height="{alto}" rx="4"/>'


def pierna_bipeda(x: float, escala: float = 1.0) -> str:
    """Pierna flexionada de bípedo (muslo, tibia y pie)."""
    s = escala
    puntos = [
        (x, 80 * s + (1 - s) * SUELO),
        (x + 18 * s, 82 * s + (1 - s) * SUELO),
        (x + 13 * s, 106 * s + (1 - s) * SUELO),
        (x + 18 * s, SUELO - 3),
        (x + 26 * s, SUELO),
        (x + 4 * s, SUELO),
        (x + 3 * s, 106 * s + (1 - s) * SUELO),
    ]
    return '<polygon points="' + " ".join(f"{px:.1f},{py:.1f}" for px, py in puntos) + '"/>'


SILUETAS: dict[str, tuple[str, str]] = {
    "teropodo": (
        "Silueta de terópodo",
        '<polygon points="88,60 6,74 88,84"/>'
        '<ellipse cx="118" cy="70" rx="40" ry="22"/>'
        '<path d="M146,58 L176,32 L214,34 L220,47 L202,51 L198,57 L180,59 L160,80 Z"/>'
        '<polygon points="150,78 166,88 161,92 146,83"/>' + pierna_bipeda(96) + pierna_bipeda(112),
    ),
    "ave": (
        "Silueta de ave primitiva",
        '<polygon points="100,70 36,92 40,100 104,82"/>'
        '<polygon points="98,74 44,104 50,108 104,84"/>'
        '<ellipse cx="122" cy="72" rx="28" ry="16"/>'
        '<path d="M140,64 Q150,40 160,44 L170,48 L182,50 L170,55 L160,58 Q154,66 148,76 Z"/>'
        '<path d="M112,64 Q90,24 60,12 Q104,22 140,58 Z"/>'
        '<polygon points="118,84 116,128 124,130 124,84"/>'
        '<polygon points="130,84 132,128 140,130 136,84"/>',
    ),
    "sauropodomorfo": (
        "Silueta de saurópodo",
        '<polygon points="66,70 4,104 8,108 70,92"/>'
        '<ellipse cx="110" cy="78" rx="52" ry="28"/>'
        '<polygon points="138,64 198,14 212,22 160,86"/>'
        '<ellipse cx="210" cy="16" rx="14" ry="7"/>' + pierna(74) + pierna(92) + pierna(126) + pierna(144),
    ),
    "ornitopodo": (
        "Silueta de ornitópodo",
        '<polygon points="84,60 8,54 86,82"/>'
        '<ellipse cx="116" cy="70" rx="42" ry="24"/>'
        '<path d="M146,58 L166,38 L196,40 L214,50 L210,58 L192,56 L174,62 L158,80 Z"/>'
        '<polygon points="138,82 148,122 156,122 146,80"/>' + pierna_bipeda(96) + pierna_bipeda(112),
    ),
    "ceratopsio": (
        "Silueta de ceratopsio",
        '<polygon points="62,76 14,92 62,96"/>'
        '<ellipse cx="104" cy="84" rx="48" ry="28"/>'
        '<ellipse cx="160" cy="62" rx="20" ry="30"/>'
        '<polygon points="148,66 200,72 212,86 182,98 152,94"/>'
        '<polygon points="172,68 194,38 182,70"/>'
        '<polygon points="160,62 180,34 168,64"/>'
        '<polygon points="200,74 214,60 208,80"/>'
        + pierna(76, alto=32)
        + pierna(94, alto=32)
        + pierna(124, alto=32),
    ),
    "paquicefalosaurio": (
        "Silueta de paquicefalosaurio",
        '<polygon points="88,62 10,70 88,84"/>'
        '<ellipse cx="118" cy="72" rx="38" ry="22"/>'
        '<polygon points="144,62 168,48 178,56 156,82"/>'
        '<circle cx="186" cy="44" r="16"/>'
        '<polygon points="194,48 214,54 198,60"/>'
        '<polygon points="148,80 162,90 158,94 144,84"/>' + pierna_bipeda(96) + pierna_bipeda(112),
    ),
    "estegosaurio": (
        "Silueta de estegosaurio",
        '<polygon points="62,80 12,68 14,76 62,96"/>'
        '<polygon points="20,72 8,52 28,70"/>'
        '<polygon points="30,75 24,54 38,73"/>'
        '<ellipse cx="110" cy="86" rx="50" ry="26"/>'
        '<polygon points="156,86 194,94 196,104 158,102"/>'
        '<polygon points="72,72 82,46 94,66"/>'
        '<polygon points="90,64 104,32 118,60"/>'
        '<polygon points="112,60 128,30 140,62"/>'
        '<polygon points="134,66 148,42 156,74"/>'
        + pierna(80, alto=30)
        + pierna(96, alto=30)
        + pierna(130, alto=30),
    ),
    "anquilosaurio": (
        "Silueta de anquilosaurio",
        '<polygon points="60,90 20,94 20,100 60,104"/>'
        '<ellipse cx="18" cy="97" rx="13" ry="10"/>'
        '<ellipse cx="114" cy="94" rx="58" ry="22"/>'
        '<polygon points="166,88 198,92 202,106 170,108"/>'
        '<polygon points="64,86 58,74 74,82"/>'
        '<polygon points="90,76 88,62 102,74"/>'
        '<polygon points="120,74 122,60 132,74"/>'
        '<polygon points="150,80 158,68 162,84"/>' + pierna(76, alto=22) + pierna(140, alto=22),
    ),
    "ornitisquio_basal": (
        "Silueta de ornitisquio pequeño",
        '<polygon points="96,70 10,76 96,86"/>'
        '<ellipse cx="122" cy="78" rx="30" ry="16"/>'
        '<polygon points="142,70 162,52 170,58 150,86"/>'
        '<ellipse cx="174" cy="52" rx="14" ry="8"/>'
        '<polygon points="146,86 156,94 152,97 142,90"/>' + pierna_bipeda(104, 0.8) + pierna_bipeda(118, 0.8),
    ),
    "generica": (
        "Silueta genérica de dinosaurio",
        '<polygon points="70,74 10,90 72,92"/>'
        '<ellipse cx="112" cy="80" rx="46" ry="26"/>'
        '<polygon points="142,68 174,40 186,48 158,86"/>'
        '<ellipse cx="186" cy="42" rx="16" ry="9"/>' + pierna(84) + pierna(128),
    ),
}


def svg(titulo: str, formas: str) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 230 140" role="img" '
        f'aria-label="{titulo}">\n'
        f"  <title>{titulo}</title>\n"
        "  <!-- Silueta original de Taxodino (MIT). -->\n"
        f'  <g fill="{COLOR}">{formas}</g>\n'
        "</svg>\n"
    )


COMPONENTES = DESTINO.parents[1] / "components" / "siluetas.generadas.tsx"
ETIQUETAS_RN = {
    "rect": "Rect",
    "ellipse": "Ellipse",
    "circle": "Circle",
    "polygon": "Polygon",
    "path": "Path",
}


def a_jsx(formas: str) -> str:
    """Convierte las formas SVG a elementos de react-native-svg (mismos atributos)."""
    for svg_tag, rn_tag in ETIQUETAS_RN.items():
        formas = formas.replace(f"<{svg_tag} ", f"<{rn_tag} ")
    return formas.replace("/><", "/>\n      <")


def componentes_tsx() -> str:
    """Módulo TSX con una función por silueta, para la app (funciona en Expo Go)."""
    partes = [
        "// ARCHIVO GENERADO por data/scripts/generar_siluetas.py: no lo edites a mano.",
        "// Siluetas originales de Taxodino (MIT), una por grupo y una genérica.",
        "import type { ReactElement } from 'react';",
        "import { Circle, Ellipse, Path, Polygon, Rect } from 'react-native-svg';",
        "",
        "export const VIEWBOX_SILUETA = '0 0 230 140';",
        "",
        "export const SILUETAS: Record<string, { titulo: string; formas: () => ReactElement }> = {",
    ]
    for grupo, (titulo, formas) in SILUETAS.items():
        partes += [
            f"  {grupo}: {{",
            f"    titulo: {json.dumps(titulo, ensure_ascii=False)},",
            "    formas: () => (",
            "      <>",
            f"      {a_jsx(formas)}",
            "      </>",
            "    ),",
            "  },",
        ]
    partes += ["};", ""]
    return "\n".join(partes)


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    for grupo, (titulo, formas) in SILUETAS.items():
        (DESTINO / f"{grupo}.svg").write_text(svg(titulo, formas), encoding="utf-8", newline="\n")
    COMPONENTES.write_text(componentes_tsx(), encoding="utf-8", newline="\n")
    print(f"{len(SILUETAS)} siluetas en {DESTINO} y {COMPONENTES.name}")


if __name__ == "__main__":
    main()
