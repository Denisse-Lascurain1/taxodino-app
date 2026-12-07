"""Los atajos «Prueba con…» de Buscar (mobile/lib/atajosBusqueda.json) deben existir en el catálogo.

Es una lista elegida a mano, no un dato: si un género sale del catálogo al reconstruirlo, esta prueba
avisa para quitarlo de la app en lugar de mostrar un atajo que no encuentra nada.
"""

import csv
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ATAJOS = RAIZ / "mobile" / "lib" / "atajosBusqueda.json"
CATALOGO = RAIZ / "data" / "clean" / "dinosaurios_limpio.csv"


def test_atajos_existen_en_el_catalogo() -> None:
    atajos = json.loads(ATAJOS.read_text(encoding="utf-8"))
    with CATALOGO.open(encoding="utf-8", newline="") as f:
        nombres = {fila["nombre_cientifico"] for fila in csv.DictReader(f)}
    assert len(atajos) == len(set(atajos)), "Hay atajos repetidos."
    faltan = [a for a in atajos if a not in nombres]
    assert not faltan, f"Atajos que ya no están en el catálogo: {faltan}"
