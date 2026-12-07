r"""Evaluación del recomendador en el conjunto de **prueba**, una sola vez (etapa 3, ADR-0022).

    cd ml
    .\.venv\Scripts\python evaluate.py

Compara, con las mismas exclusiones (favoritos, me gusta y no me interesa) y K=10:

- el modelo v1 elegido en `train.py` (models/modelo_v1.pt), con el límite de 4 por grupo de la API;
- el modelo con respaldo: «Según tus gustos» para quien tiene menos de 3 positivos visibles (lo que
  servirá la API en la etapa 4);
- «Según tus gustos» (ADR-0015) y populares, las líneas base;
- el oráculo, que ordena por el gusto real (que el modelo no ve), con el mismo límite de 4 por grupo.

Segmentos (solo se guardan en el JSON): todos, poca historia (menos de 3 dinosaurios con me gusta o
favorito visibles) y sin cuestionario.

Criterio de activación, sobre todos los usuarios de prueba: el modelo se activa solo si supera a
«Según tus gustos» en Recall@10 **y** en NDCG@10 sin bajar la cobertura del catálogo.

Escribe models/resultados_prueba_v1.json y llena `prueba` en models/modelo_v1.json. Si `prueba` ya
está lleno, se niega a correr otra vez: el conjunto de prueba se mira una sola vez. `--ensayo` corre lo
mismo sobre validación sin escribir nada.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import torch

from src.caracteristicas import excluidos, vector_cuestionario
from src.division import dividir
from src.entrenamiento import cargar_datos, cargar_usuarios, recomendaciones
from src.lineas_base import oraculo, populares, popularidad, segun_tus_gustos
from src.metricas import diversidad, ndcg, recall, resumir
from src.modelo import DosTorres
from src.sinteticos import SEMILLA

CARPETA_ML = Path(__file__).resolve().parent
CARPETA_MODELOS = CARPETA_ML / "models"
MIN_POSITIVOS_MODELO = 3  # con menos, la API usa «Según tus gustos»
N_BOOTSTRAP = 2000

MODELO = "Modelo v1"
RESPALDO = "Modelo v1 + respaldo"
GUSTOS = "Según tus gustos"
POPULARES = "Populares"
ORACULO = "Oráculo (gusto real)"


def _r(valor: float) -> float:
    return round(float(valor), 4)


def cargar_modelo(datos) -> DosTorres:  # noqa: ANN001
    guardado = torch.load(CARPETA_MODELOS / "modelo_v1.pt", weights_only=True)
    modelo = DosTorres(datos.caracteristicas, len(vector_cuestionario({}, datos.vocab)))
    modelo.load_state_dict(guardado["estado"])
    modelo.eval()
    return modelo


def bootstrap(a: list[float], b: list[float], rng: np.random.Generator) -> dict[str, float]:
    """Diferencia media a − b con intervalo del 95 % (remuestreo pareado por usuario)."""
    diferencias = np.array(a) - np.array(b)
    medias = [
        diferencias[rng.integers(0, len(diferencias), len(diferencias))].mean() for _ in range(N_BOOTSTRAP)
    ]
    return {
        "diferencia": _r(diferencias.mean()),
        "ic95_inferior": _r(np.percentile(medias, 2.5)),
        "ic95_superior": _r(np.percentile(medias, 97.5)),
    }


def main() -> None:
    argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    argumentos.add_argument("--forzar", action="store_true")
    argumentos.add_argument(
        "--ensayo", action="store_true", help="corre todo sobre validación, sin ablación y sin escribir nada"
    )
    args = argumentos.parse_args()

    ruta_meta = CARPETA_MODELOS / "modelo_v1.json"
    metadatos = json.loads(ruta_meta.read_text(encoding="utf-8"))
    if metadatos.get("prueba") is not None and not args.forzar and not args.ensayo:
        raise SystemExit("El conjunto de prueba ya se evaluó (modelo_v1.json → prueba). No se repite.")

    datos = cargar_datos()
    catalogo, indice = datos.catalogo, datos.indice
    division = dividir(cargar_usuarios(), SEMILLA)
    conjunto = "validacion" if args.ensayo else "prueba"
    casos = division.validacion if args.ensayo else division.prueba
    print(f"{conjunto}: {len(casos)} usuarios evaluables ({division.no_evaluables[conjunto]} fuera)")

    modelo = cargar_modelo(datos)
    lista_modelo, relevantes = recomendaciones(modelo, datos, casos)
    conteo = popularidad(division.entrenamiento, indice, len(catalogo))
    listas = {MODELO: lista_modelo, GUSTOS: [], POPULARES: [], ORACULO: [], RESPALDO: []}
    poca_historia, sin_cuestionario = [], []
    for f, c in enumerate(casos):
        excluir = excluidos(c.historia, indice)
        positivos = {n for n, t in c.historia if t in ("me_gusta", "favorito")}
        gustos = segun_tus_gustos(c.usuario.cuestionario, excluir, catalogo)
        listas[GUSTOS].append(gustos)
        listas[POPULARES].append(populares(conteo, excluir))
        listas[ORACULO].append(oraculo(c.usuario, excluir, catalogo))
        listas[RESPALDO].append(lista_modelo[f] if len(positivos) >= MIN_POSITIVOS_MODELO else gustos)
        poca_historia.append(len(positivos) < MIN_POSITIVOS_MODELO)
        sin_cuestionario.append(not any(c.usuario.cuestionario.values()))

    segmentos = {
        "todos": [True] * len(casos),
        "poca_historia": poca_historia,
        "sin_cuestionario": sin_cuestionario,
    }
    resultados: dict = {"usuarios": {s: int(sum(m)) for s, m in segmentos.items()}, "metodos": {}}
    for metodo, ls in listas.items():
        resultados["metodos"][metodo] = {}
        for segmento, mascara in segmentos.items():
            sel = [i for i, m in enumerate(mascara) if m]
            if not sel:
                continue
            sub_listas, sub_rel = [ls[i] for i in sel], [relevantes[i] for i in sel]
            resultados["metodos"][metodo][segmento] = {
                k: _r(v)
                for k, v in {
                    **resumir(sub_listas, sub_rel, len(catalogo)),
                    **diversidad(sub_listas, catalogo),
                }.items()
            }

    rng = np.random.default_rng(SEMILLA)
    resultados["diferencia_modelo_menos_gustos"] = {
        "recall@10": bootstrap(
            [recall(a, r) for a, r in zip(listas[MODELO], relevantes, strict=True)],
            [recall(b, r) for b, r in zip(listas[GUSTOS], relevantes, strict=True)],
            rng,
        ),
        "ndcg@10": bootstrap(
            [ndcg(a, r) for a, r in zip(listas[MODELO], relevantes, strict=True)],
            [ndcg(b, r) for b, r in zip(listas[GUSTOS], relevantes, strict=True)],
            rng,
        ),
    }

    m, g = resultados["metodos"][MODELO]["todos"], resultados["metodos"][GUSTOS]["todos"]
    criterio = {
        "recall@10": m["recall@10"] > g["recall@10"],
        "ndcg@10": m["ndcg@10"] > g["ndcg@10"],
        "cobertura": m["cobertura"] >= g["cobertura"],
    }
    resultados["activacion"] = {"criterio": criterio, "activar": all(criterio.values())}
    if args.ensayo:
        for k, v in resultados["metodos"].items():
            print(f"  {k:24s} {v['todos']}")
        print(f"  segmentos: {resultados['usuarios']}")
        print(f"  {resultados['diferencia_modelo_menos_gustos']}")
        print(f"  {resultados['activacion']}")
        return

    (CARPETA_MODELOS / "resultados_prueba_v1.json").write_text(
        json.dumps(resultados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    metadatos["prueba"] = {
        "usuarios": len(casos),
        "modelo": resultados["metodos"][MODELO]["todos"],
        "segun_tus_gustos": resultados["metodos"][GUSTOS]["todos"],
        "activar": resultados["activacion"]["activar"],
        "detalle": "models/resultados_prueba_v1.json",
    }
    ruta_meta.write_text(json.dumps(metadatos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    orden = [POPULARES, GUSTOS, MODELO, RESPALDO, ORACULO]
    todos = {k: resultados["metodos"][k]["todos"] for k in orden}

    print("\nPrueba, todos (K=10):")
    for k in orden:
        v = todos[k]
        print(
            f"  {k:24s} recall {v['recall@10']:.4f}  ndcg {v['ndcg@10']:.4f}  cobertura {v['cobertura']:.3f}"
        )
    print(f"Diferencia modelo − gustos: {resultados['diferencia_modelo_menos_gustos']}")
    print(f"Activación: {resultados['activacion']}")


if __name__ == "__main__":
    main()
