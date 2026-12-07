"""Entrenamiento del modelo de dos torres con los usuarios sintéticos (ADR-0021).

Solo usa **entrenamiento** y **validación**: el conjunto de prueba no se carga aquí (se mira una sola
vez en `evaluate.py`, ADR-0022).

Cada época, cada usuario de entrenamiento da varias muestras. En cada muestra:

- se elige un **objetivo** al azar entre los dinosaurios con los que interactuó (sin «no me interesa»)
  y se esconden **todas** sus interacciones con él, como en validación;
- se esconde además una parte al azar de sus otros positivos (hasta 40 %) y, a veces (10 %), toda su
  historia, para que la torre aprenda también el arranque en frío solo con el cuestionario;
- la pérdida es softmax sobre **todo el catálogo** (coseno / temperatura) ponderada por el peso de la
  señal del objetivo (vista 1, búsqueda 2, me gusta 4, favorito 5); sus otros positivos no cuentan
  como negativos;
- si tiene «no me interesa», la mitad de las veces se esconde uno y se agrega un término logístico que
  lo empuja hacia abajo, con peso 3.

Se para cuando NDCG@10 de validación no mejora en `paciencia` épocas y se queda con la mejor época.
"""

import json
import random
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F  # noqa: N812

from src.caracteristicas import (
    PESO_NO_ME_INTERESA,
    Vocabulario,
    caracteristicas_dinosaurios,
    excluidos,
    pesos_historia,
    quitar,
    vector_cuestionario,
)
from src.catalogo import Catalogo, cargar_catalogo
from src.division import CasoEvaluacion, dividir
from src.metricas import resumir
from src.modelo import DosTorres
from src.recomendar import recomendar
from src.sinteticos import SEMILLA, desde_dict

CARPETA_DATOS = Path(__file__).resolve().parents[1] / "data"


@dataclass(frozen=True)
class Configuracion:
    epocas_max: int = 60
    paciencia: int = 6
    tamano_lote: int = 256
    muestras_por_usuario: int = 4
    tasa_aprendizaje: float = 3e-3
    decaimiento_pesos: float = 1e-4
    temperatura: float = 0.1
    peso_no_me_interesa: float = PESO_NO_ME_INTERESA
    prob_sin_historia: float = 0.10
    max_escondido_extra: float = 0.40
    prob_negativo_objetivo: float = 0.50
    sin: tuple[str, ...] = ()  # ablación: "dieta", "grupo"
    semilla: int = SEMILLA


@dataclass
class UsuarioCodificado:
    cuestionario: np.ndarray
    positivos: dict[int, float]
    negativos: set[int]


@dataclass
class Datos:
    """Lo que necesita el entrenamiento. A propósito no incluye el conjunto de prueba."""

    catalogo: Catalogo
    vocab: Vocabulario
    caracteristicas: np.ndarray
    indice: dict[str, int]
    entrenamiento: list[UsuarioCodificado]
    validacion: list[CasoEvaluacion]


@dataclass
class Resultado:
    modelo: DosTorres
    configuracion: Configuracion
    mejor_epoca: int
    validacion: dict[str, float]
    historial: list[dict[str, float]] = field(default_factory=list)
    segundos: float = 0.0


def fijar_semillas(semilla: int) -> None:
    random.seed(semilla)
    np.random.seed(semilla)  # noqa: NPY002
    torch.manual_seed(semilla)


def cargar_usuarios(carpeta: Path = CARPETA_DATOS) -> list:
    ruta = carpeta / "usuarios_sinteticos.jsonl"
    if not ruta.exists():
        raise SystemExit("Faltan los usuarios sintéticos: corre antes `python generar_datos.py`.")
    with ruta.open(encoding="utf-8") as f:
        return [desde_dict(json.loads(linea)) for linea in f if linea.strip()]


def cargar_datos(carpeta: Path = CARPETA_DATOS) -> Datos:
    catalogo = cargar_catalogo()
    vocab = Vocabulario.de_catalogo(catalogo)
    indice = {d.nombre_cientifico: d.indice for d in catalogo.dinosaurios}
    usuarios = cargar_usuarios(carpeta)
    division = dividir(usuarios, SEMILLA)
    guardada = json.loads((carpeta / "division.json").read_text(encoding="utf-8"))
    if [u.id for u in division.entrenamiento] != guardada["entrenamiento"]:
        raise SystemExit("division.json no coincide con los usuarios: regenera con `generar_datos.py`.")
    entrenamiento = [
        UsuarioCodificado(
            vector_cuestionario(u.cuestionario, vocab), *pesos_historia(u.interacciones, indice)
        )
        for u in division.entrenamiento
    ]
    return Datos(
        catalogo=catalogo,
        vocab=vocab,
        caracteristicas=caracteristicas_dinosaurios(catalogo, vocab),
        indice=indice,
        entrenamiento=entrenamiento,
        validacion=division.validacion,
    )


# --- Muestras --------------------------------------------------------------------------------------


@dataclass
class Muestra:
    usuario: int
    positivos: dict[int, float]
    negativos: list[int]
    objetivo: int
    peso: float
    negativo_objetivo: int  # -1 si no hay
    mascara: list[int]  # sus otros positivos: no cuentan como negativos


def muestras_de_epoca(usuarios: list[UsuarioCodificado], cfg: Configuracion, rng: np.random.Generator):
    muestras = []
    for u_i, u in enumerate(usuarios):
        candidatos = sorted(u.positivos)
        if not candidatos:
            continue
        for _ in range(cfg.muestras_por_usuario):
            objetivo = candidatos[int(rng.integers(len(candidatos)))]
            otros = [i for i in candidatos if i != objetivo]
            if rng.random() < cfg.prob_sin_historia:  # arranque en frío: solo el cuestionario
                visibles: list[int] = []
                negativos: list[int] = []
            else:
                proporcion = rng.uniform(0.0, cfg.max_escondido_extra)
                visibles = [i for i in otros if rng.random() >= proporcion]
                negativos = sorted(u.negativos)
            negativo_objetivo = -1
            if negativos and rng.random() < cfg.prob_negativo_objetivo:
                negativo_objetivo = negativos.pop(int(rng.integers(len(negativos))))
            muestras.append(
                Muestra(
                    usuario=u_i,
                    positivos={i: u.positivos[i] for i in visibles},
                    negativos=negativos,
                    objetivo=objetivo,
                    peso=u.positivos[objetivo],
                    negativo_objetivo=negativo_objetivo,
                    mascara=otros,
                )
            )
    return muestras


def _tensores_historia(
    historias: list[tuple[dict[int, float], list[int] | set[int]]], n: int
) -> tuple[torch.Tensor, torch.Tensor]:
    pos = np.zeros((len(historias), n), dtype=np.float32)
    neg = np.zeros((len(historias), n), dtype=np.float32)
    for fila, (positivos, negativos) in enumerate(historias):
        for i, p in positivos.items():
            pos[fila, i] = p
        for i in negativos:
            neg[fila, i] = 1.0
    return torch.from_numpy(pos), torch.from_numpy(neg)


# --- Entrenamiento y validación ---------------------------------------------------------------------


def evaluar(modelo: DosTorres, datos: Datos, casos: list[CasoEvaluacion], mascara_c: np.ndarray) -> dict:
    """Métricas @10 con la misma exclusión y el mismo límite por grupo que la API."""
    listas, relevantes = recomendaciones(modelo, datos, casos, mascara_c)
    return resumir(listas, relevantes, len(datos.catalogo))


def recomendaciones(
    modelo: DosTorres, datos: Datos, casos: list[CasoEvaluacion], mascara_c: np.ndarray | None = None
) -> tuple[list[list[int]], list[dict[int, int]]]:
    grupos = [d.grupo for d in datos.catalogo.dinosaurios]
    mascara_c = (
        np.ones(len(vector_cuestionario({}, datos.vocab)), np.float32) if mascara_c is None else mascara_c
    )
    cuestionarios = np.stack([vector_cuestionario(c.usuario.cuestionario, datos.vocab) for c in casos])
    historias = [pesos_historia(c.historia, datos.indice) for c in casos]
    pos, neg = _tensores_historia(historias, len(datos.catalogo))
    modelo.eval()
    with torch.no_grad():
        embeddings = modelo.embeddings_dinosaurios()
        usuarios = modelo.torre_usuario(torch.from_numpy(cuestionarios * mascara_c), pos, neg, embeddings)
        puntuaciones = (usuarios @ embeddings.T).numpy()
    listas = [
        recomendar(puntuaciones[f], excluidos(c.historia, datos.indice), grupos) for f, c in enumerate(casos)
    ]
    relevantes = [{datos.indice[n]: r for n, r in c.relevantes.items()} for c in casos]
    return listas, relevantes


def entrenar(datos: Datos, cfg: Configuracion = Configuracion(), mostrar: bool = True) -> Resultado:  # noqa: B008
    fijar_semillas(cfg.semilla)
    rng = np.random.default_rng(cfg.semilla)
    mascara_d, mascara_c = quitar(cfg.sin, datos.vocab)
    modelo = DosTorres(datos.caracteristicas * mascara_d, len(mascara_c))
    optimizador = torch.optim.AdamW(
        modelo.parameters(), lr=cfg.tasa_aprendizaje, weight_decay=cfg.decaimiento_pesos
    )
    cuestionarios = np.stack([u.cuestionario * mascara_c for u in datos.entrenamiento])
    n = len(datos.catalogo)

    inicio = time.perf_counter()
    historial: list[dict[str, float]] = []
    mejor = {"ndcg@10": -1.0}
    mejor_estado, mejor_epoca, sin_mejora = None, 0, 0
    for epoca in range(1, cfg.epocas_max + 1):
        modelo.train()
        muestras = muestras_de_epoca(datos.entrenamiento, cfg, rng)
        orden = rng.permutation(len(muestras))
        suma_perdida, suma_peso = 0.0, 0.0
        for desde in range(0, len(orden), cfg.tamano_lote):
            lote = [muestras[i] for i in orden[desde : desde + cfg.tamano_lote]]
            pos, neg = _tensores_historia([(m.positivos, m.negativos) for m in lote], n)
            cuestionario = torch.from_numpy(cuestionarios[[m.usuario for m in lote]])
            objetivo = torch.tensor([m.objetivo for m in lote])
            peso = torch.tensor([m.peso for m in lote])
            mascara = torch.zeros((len(lote), n), dtype=torch.bool)
            for fila, m in enumerate(lote):
                mascara[fila, m.mascara] = True

            embeddings = modelo.embeddings_dinosaurios()
            usuarios = modelo.torre_usuario(cuestionario, pos, neg, embeddings)
            logits = (usuarios @ embeddings.T / cfg.temperatura).masked_fill(mascara, float("-inf"))
            perdida = (peso * F.cross_entropy(logits, objetivo, reduction="none")).sum()
            normalizador = peso.sum()
            con_negativo = [f for f, m in enumerate(lote) if m.negativo_objetivo >= 0]
            if con_negativo:
                negativos = torch.tensor([lote[f].negativo_objetivo for f in con_negativo])
                coseno = (usuarios[con_negativo] * embeddings[negativos]).sum(1)
                perdida = perdida + cfg.peso_no_me_interesa * F.softplus(coseno / cfg.temperatura).sum()
                normalizador = normalizador + cfg.peso_no_me_interesa * len(con_negativo)
            perdida = perdida / normalizador

            optimizador.zero_grad()
            perdida.backward()
            optimizador.step()
            suma_perdida += perdida.item() * len(lote)
            suma_peso += len(lote)

        metricas = evaluar(modelo, datos, datos.validacion, mascara_c)
        historial.append({"epoca": epoca, "perdida": suma_perdida / suma_peso, **metricas})
        if mostrar:
            print(
                f"  época {epoca:2d}  pérdida {suma_perdida / suma_peso:.4f}  "
                f"val recall@10 {metricas['recall@10']:.4f}  ndcg@10 {metricas['ndcg@10']:.4f}  "
                f"cobertura {metricas['cobertura']:.3f}"
            )
        if metricas["ndcg@10"] > mejor["ndcg@10"]:
            mejor, mejor_epoca, sin_mejora = metricas, epoca, 0
            mejor_estado = {k: v.clone() for k, v in modelo.state_dict().items()}
        else:
            sin_mejora += 1
            if sin_mejora >= cfg.paciencia:
                break

    modelo.load_state_dict(mejor_estado)
    modelo.eval()
    return Resultado(
        modelo=modelo,
        configuracion=cfg,
        mejor_epoca=mejor_epoca,
        validacion=mejor,
        historial=historial,
        segundos=time.perf_counter() - inicio,
    )


def configuracion_como_dict(cfg: Configuracion) -> dict:
    return {k: list(v) if isinstance(v, tuple) else v for k, v in asdict(cfg).items()}
