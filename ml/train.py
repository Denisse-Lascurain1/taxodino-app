r"""Entrena el recomendador de dos torres con los usuarios sintéticos (etapa 2 de la v0.5.0).

    cd ml
    .\.venv\Scripts\python generar_datos.py   # si no existe ml/data/
    .\.venv\Scripts\python train.py           # 5 semillas + ablaciones (unos minutos en CPU)
    .\.venv\Scripts\python train.py --sin-ablacion
    .\.venv\Scripts\python train.py --busqueda  # búsqueda de hiperparámetros → models/busqueda_v1.json

Usa solo entrenamiento y validación; el conjunto de prueba se mira una vez en `evaluate.py`.

El resultado cambia bastante con la semilla (más que entre hiperparámetros razonables), así que se
entrena con `SEMILLAS` y se queda el de mejor NDCG@10 **de validación**; se guardan todas para reportar
la variación. Las ablaciones se promedian sobre las mismas semillas.

Escribe:
- models/modelo_v1.pt: pesos de PyTorch (fuera de git);
- models/embeddings_v1.csv: embedding de cada dinosaurio, para pgvector en la etapa 4 (fuera de git);
- models/modelo_v1.json: metadatos (fecha, semillas, hiperparámetros, tiempo, historial, validación,
  ablación) — en git;
- ../backend/app/recomendador/modelo_v1.json: torre de usuario para servir sin PyTorch — en git.
"""

import argparse
import csv
import itertools
import json
import platform
import statistics
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import torch

from src.entrenamiento import Configuracion, Datos, Resultado, cargar_datos, configuracion_como_dict, entrenar
from src.modelo import DIMENSION, contar_parametros, exportar_torre_usuario

VERSION = "v1"
SEMILLAS = (42, 1, 2, 3, 4)
CARPETA_ML = Path(__file__).resolve().parent
CARPETA_MODELOS = CARPETA_ML / "models"
RUTA_SERVICIO = CARPETA_ML.parent / "backend" / "app" / "recomendador" / f"modelo_{VERSION}.json"
ABLACIONES = {"sin_dieta": ("dieta",), "sin_grupo": ("grupo",), "sin_dieta_ni_grupo": ("dieta", "grupo")}
BUSQUEDA = {"tasa_aprendizaje": (3e-3, 1e-3), "temperatura": (0.1, 0.2, 0.05), "muestras_por_usuario": (4, 8)}
METRICAS = ("recall@10", "ndcg@10", "precision@10", "cobertura")


def _redondear(metricas: dict) -> dict:
    return {k: round(v, 4) if isinstance(v, float) else v for k, v in metricas.items()}


def resumen(resultado: Resultado) -> dict:
    return {
        "semilla": resultado.configuracion.semilla,
        "mejor_epoca": resultado.mejor_epoca,
        "epocas_entrenadas": len(resultado.historial),
        "segundos": round(resultado.segundos, 1),
        "validacion": _redondear(resultado.validacion),
    }


def promedio(resultados: list[Resultado]) -> dict:
    return {
        m: {
            "media": round(statistics.mean(r.validacion[m] for r in resultados), 4),
            "desviacion": round(statistics.stdev(r.validacion[m] for r in resultados), 4),
        }
        for m in METRICAS
    }


def varias_semillas(datos: Datos, cfg: Configuracion, nombre: str) -> list[Resultado]:
    resultados = []
    for semilla in SEMILLAS:
        r = entrenar(datos, replace(cfg, semilla=semilla), mostrar=False)
        v = r.validacion
        print(
            f"  {nombre} semilla {semilla:2d}: época {r.mejor_epoca:2d}, recall@10 {v['recall@10']:.4f}, "
            f"ndcg@10 {v['ndcg@10']:.4f}, cobertura {v['cobertura']:.3f} ({r.segundos:.0f} s)",
            flush=True,
        )
        resultados.append(r)
    return resultados


def guardar_embeddings(resultado: Resultado, nombres: list[str], ruta: Path) -> None:
    with torch.no_grad():
        embeddings = resultado.modelo.embeddings_dinosaurios().tolist()
    with ruta.open("w", encoding="utf-8", newline="") as f:
        escritor = csv.writer(f)
        escritor.writerow(["nombre_cientifico", "embedding"])
        for nombre, vector in zip(nombres, embeddings, strict=True):
            escritor.writerow([nombre, "[" + ",".join(f"{v:.7g}" for v in vector) + "]"])


def busqueda(datos: Datos) -> None:
    """Rejilla pequeña, con validación y la semilla 42 (registro de lo que se probó)."""
    filas = []
    for valores in itertools.product(*BUSQUEDA.values()):
        cfg = Configuracion(**dict(zip(BUSQUEDA, valores, strict=True)))
        r = entrenar(datos, cfg, mostrar=False)
        filas.append({**dict(zip(BUSQUEDA, valores, strict=True)), **resumen(r)})
        print(f"  {dict(zip(BUSQUEDA, valores, strict=True))} → {_redondear(r.validacion)}", flush=True)
    ruta = CARPETA_MODELOS / f"busqueda_{VERSION}.json"
    CARPETA_MODELOS.mkdir(exist_ok=True)
    ruta.write_text(json.dumps(filas, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Escrito: {ruta.relative_to(CARPETA_ML.parent)}")


def main() -> None:
    argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    argumentos.add_argument("--sin-ablacion", action="store_true", help="solo el modelo completo")
    argumentos.add_argument("--busqueda", action="store_true", help="solo la búsqueda de hiperparámetros")
    args = argumentos.parse_args()

    datos = cargar_datos()
    print(
        f"Catálogo: {len(datos.catalogo)} dinosaurios · entrenamiento: {len(datos.entrenamiento)} usuarios"
        f" · validación: {len(datos.validacion)} evaluables"
    )
    if args.busqueda:
        busqueda(datos)
        return

    cfg = Configuracion()
    print("Modelo completo:")
    completos = varias_semillas(datos, cfg, "completo")
    elegido = max(completos, key=lambda r: r.validacion["ndcg@10"])
    print(f"  elegido: semilla {elegido.configuracion.semilla} (mejor NDCG@10 de validación)")

    CARPETA_MODELOS.mkdir(exist_ok=True)
    torch.save(
        {
            "estado": elegido.modelo.state_dict(),
            "configuracion": configuracion_como_dict(elegido.configuracion),
        },
        CARPETA_MODELOS / f"modelo_{VERSION}.pt",
    )
    nombres = [d.nombre_cientifico for d in datos.catalogo.dinosaurios]
    guardar_embeddings(elegido, nombres, CARPETA_MODELOS / f"embeddings_{VERSION}.csv")
    exportar_torre_usuario(elegido.modelo, datos.vocab, VERSION, RUTA_SERVICIO)

    ablacion = {"completo": promedio(completos)}
    if not args.sin_ablacion:
        for nombre, sin in ABLACIONES.items():
            print(f"Ablación {nombre}:")
            ablacion[nombre] = promedio(varias_semillas(datos, replace(cfg, sin=sin), nombre))

    metadatos = {
        "version": VERSION,
        "fecha_entrenamiento": datetime.now(UTC).isoformat(timespec="seconds"),
        "datos": {
            "tipo": "usuarios sintéticos (ADR-0021); las métricas miden las reglas del generador",
            "usuarios_entrenamiento": len(datos.entrenamiento),
            "usuarios_validacion_evaluables": len(datos.validacion),
            "dinosaurios": len(datos.catalogo),
        },
        "dimension": DIMENSION,
        "parametros": contar_parametros(elegido.modelo),
        "hiperparametros": configuracion_como_dict(elegido.configuracion),
        "seleccion": "mejor NDCG@10 de validación entre las semillas " + ", ".join(map(str, SEMILLAS)),
        "entorno": {
            "torch": torch.__version__,
            "python": platform.python_version(),
            "hilos": torch.get_num_threads(),
        },
        **resumen(elegido),
        "semillas": [resumen(r) for r in completos],
        "historial": [_redondear(h) for h in elegido.historial],
        "ablacion_validacion": ablacion,
        "prueba": None,  # se llena una sola vez en la etapa 3 (evaluate.py)
    }
    ruta = CARPETA_MODELOS / f"modelo_{VERSION}.json"
    ruta.write_text(json.dumps(metadatos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(f"\nValidación (K=10), media ± desviación sobre {len(SEMILLAS)} semillas:")
    print(f"  {'variante':20s} {'recall':>16s} {'ndcg':>16s} {'cobertura':>16s}")
    for nombre, m in ablacion.items():
        celdas = [
            f"{m[k]['media']:.4f} ± {m[k]['desviacion']:.4f}" for k in ("recall@10", "ndcg@10", "cobertura")
        ]
        print(f"  {nombre:20s} " + " ".join(f"{c:>16s}" for c in celdas))
    print(
        f"\nEscrito: {ruta.relative_to(CARPETA_ML.parent)} y {RUTA_SERVICIO.relative_to(CARPETA_ML.parent)}"
    )


if __name__ == "__main__":
    main()
