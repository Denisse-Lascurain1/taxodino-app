r"""Genera los usuarios sintéticos y su división en ml/data/ (fuera de git; ADR-0021).

    cd ml
    .\.venv\Scripts\python generar_datos.py

Escribe:
- data/usuarios_sinteticos.jsonl: un usuario por línea (cuestionario, gusto real e interacciones);
- data/division.json: ids de cada conjunto y lo escondido en validación y prueba;
- data/resumen_sinteticos.json: los números que se citan en docs/ml/datos-sinteticos.md.
"""

import json
import statistics
from collections import Counter
from pathlib import Path

from src.catalogo import cargar_catalogo
from src.division import dividir, positivos
from src.sinteticos import N_USUARIOS, SEMILLA, TIPOS, como_dict, generar

CARPETA_DATOS = Path(__file__).resolve().parent / "data"


def resumen(usuarios, division, catalogo) -> dict:  # noqa: ANN001
    por_tipo = Counter(tipo for u in usuarios for _, tipo in u.interacciones)
    vistas = [sum(t == "vista" for _, t in u.interacciones) for u in usuarios]
    n_positivos = [len(positivos(u.interacciones)) for u in usuarios]
    respondidas = Counter(sum(bool(v) for v in u.cuestionario.values()) for u in usuarios)
    tocados = {n for u in usuarios for n, _ in u.interacciones}
    return {
        "semilla": SEMILLA,
        "usuarios": len(usuarios),
        "dinosaurios_catalogo": len(catalogo),
        "dinosaurios_con_alguna_interaccion": len(tocados),
        "interacciones_por_tipo": {t: por_tipo[t] for t in TIPOS},
        "vistas_por_usuario": {
            "mediana": statistics.median(vistas),
            "minimo": min(vistas),
            "maximo": max(vistas),
        },
        "positivos_por_usuario": {
            "mediana": statistics.median(n_positivos),
            "sin_positivos": sum(n == 0 for n in n_positivos),
        },
        "preguntas_respondidas": {str(k): respondidas[k] for k in sorted(respondidas)},
        "conjuntos": {
            "entrenamiento": len(division.entrenamiento),
            "validacion_evaluables": len(division.validacion),
            "prueba_evaluables": len(division.prueba),
            "no_evaluables": division.no_evaluables,
        },
    }


def main() -> None:
    catalogo = cargar_catalogo()
    usuarios = generar(catalogo, N_USUARIOS, SEMILLA)
    division = dividir(usuarios, SEMILLA)
    CARPETA_DATOS.mkdir(exist_ok=True)
    with (CARPETA_DATOS / "usuarios_sinteticos.jsonl").open("w", encoding="utf-8") as f:
        for u in usuarios:
            f.write(json.dumps(como_dict(u), ensure_ascii=False) + "\n")
    (CARPETA_DATOS / "division.json").write_text(
        json.dumps(
            {
                "semilla": SEMILLA,
                "entrenamiento": [u.id for u in division.entrenamiento],
                **{
                    nombre: [{"id": c.usuario.id, "relevantes": c.relevantes} for c in casos]
                    for nombre, casos in (("validacion", division.validacion), ("prueba", division.prueba))
                },
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    datos = resumen(usuarios, division, catalogo)
    (CARPETA_DATOS / "resumen_sinteticos.json").write_text(
        json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(datos, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
