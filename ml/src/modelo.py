"""Modelo de dos torres (ADR-0004, ADR-0007): dimensión 64, vectores normalizados, coseno.

- Torre de dinosaurio: características (src/caracteristicas.py) + embedding de id (16) → MLP 128 → 64.
- Torre de usuario: cuestionario + media ponderada de los embeddings de sus positivos (vista 1,
  búsqueda 2, me gusta 4, favorito 5) + media de sus «no me interesa» + si tiene cada uno → MLP 128 → 64.

La torre de usuario se exporta a JSON para servirla sin PyTorch (`exportar_torre_usuario`).
"""

import json
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F  # noqa: N812
from torch import nn

from src.caracteristicas import PESOS_SENAL, PREGUNTAS, Vocabulario

DIMENSION = 64  # igual a DIMENSION_EMBEDDING del backend (pgvector)
OCULTA = 128
DIMENSION_ID = 16
ENTRADAS_USUARIO = (
    "cuestionario",
    "media_positivos",
    "media_negativos",
    "tiene_positivos",
    "tiene_negativos",
)


class TorreDinosaurio(nn.Module):
    def __init__(self, n_dinosaurios: int, n_caracteristicas: int) -> None:
        super().__init__()
        self.ids = nn.Embedding(n_dinosaurios, DIMENSION_ID)
        nn.init.normal_(self.ids.weight, std=0.1)
        self.mlp = nn.Sequential(
            nn.Linear(n_caracteristicas + DIMENSION_ID, OCULTA), nn.ReLU(), nn.Linear(OCULTA, DIMENSION)
        )

    def forward(self, caracteristicas: torch.Tensor) -> torch.Tensor:
        return F.normalize(self.mlp(torch.cat([caracteristicas, self.ids.weight], dim=1)), dim=1)


class TorreUsuario(nn.Module):
    def __init__(self, n_cuestionario: int) -> None:
        super().__init__()
        self.mlp = nn.Sequential(
            nn.Linear(n_cuestionario + 2 * DIMENSION + 2, OCULTA), nn.ReLU(), nn.Linear(OCULTA, DIMENSION)
        )

    def forward(
        self,
        cuestionario: torch.Tensor,  # lote × n_cuestionario
        pesos_positivos: torch.Tensor,  # lote × n_dinosaurios
        pesos_negativos: torch.Tensor,  # lote × n_dinosaurios (1 en cada «no me interesa»)
        embeddings: torch.Tensor,  # n_dinosaurios × 64
    ) -> torch.Tensor:
        suma_pos = pesos_positivos.sum(1, keepdim=True)
        suma_neg = pesos_negativos.sum(1, keepdim=True)
        media_pos = (pesos_positivos @ embeddings) / suma_pos.clamp(min=1e-8)
        media_neg = (pesos_negativos @ embeddings) / suma_neg.clamp(min=1e-8)
        entrada = torch.cat(
            [cuestionario, media_pos, media_neg, (suma_pos > 0).float(), (suma_neg > 0).float()], dim=1
        )
        return F.normalize(self.mlp(entrada), dim=1)


class DosTorres(nn.Module):
    def __init__(self, caracteristicas: np.ndarray, n_cuestionario: int) -> None:
        super().__init__()
        self.register_buffer("caracteristicas", torch.from_numpy(caracteristicas))
        self.torre_dinosaurio = TorreDinosaurio(caracteristicas.shape[0], caracteristicas.shape[1])
        self.torre_usuario = TorreUsuario(n_cuestionario)

    def embeddings_dinosaurios(self) -> torch.Tensor:
        return self.torre_dinosaurio(self.caracteristicas)


def contar_parametros(modelo: nn.Module) -> int:
    return sum(p.numel() for p in modelo.parameters())


def _redondear(valores: torch.Tensor) -> list:
    # 7 cifras significativas (precisión de float32); el JSON queda en ~0.3 MB.
    return [float(f"{v:.7g}") for v in valores.tolist()]


def exportar_torre_usuario(modelo: DosTorres, vocab: Vocabulario, version: str, ruta: Path) -> None:
    """Pesos de la torre de usuario en JSON para `backend/app/recomendador/torre_usuario.py`."""
    capas = [m for m in modelo.torre_usuario.mlp if isinstance(m, nn.Linear)]
    datos = {
        "version": version,
        "dimension": DIMENSION,
        "preguntas": list(PREGUNTAS),
        "vocabulario": vocab.a_dict(),
        "pesos_senal": PESOS_SENAL,
        "entrada": list(ENTRADAS_USUARIO),
        "activacion": "relu",
        "capas": [
            {
                "pesos": [_redondear(fila) for fila in capa.weight.detach()],
                "sesgo": _redondear(capa.bias.detach()),
            }
            for capa in capas
        ],
    }
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
