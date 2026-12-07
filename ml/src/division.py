"""División por usuario en entrenamiento, validación y prueba (ADR-0022), con semilla fija.

- 70 % / 15 % / 15 % de los usuarios; ningún usuario está en dos conjuntos.
- A cada usuario de validación y de prueba se le esconde el 20 % (al menos 1) de los dinosaurios que
  marcó con me gusta o favorito: son lo que el recomendador debe acertar. Se esconden **todas** sus
  interacciones con esos dinosaurios (también vistas y búsquedas), para que no se filtre la respuesta.
- Relevancia de lo escondido: favorito = 2, solo me gusta = 1 (para NDCG).
- Los usuarios con menos de 2 dinosaurios positivos no se pueden evaluar sin quedarse sin historia:
  se quedan fuera de las métricas y se cuenta cuántos son.
"""

from dataclasses import dataclass, field

import numpy as np

from src.sinteticos import SEMILLA, UsuarioSintetico

PROPORCION_ENTRENAMIENTO = 0.70
PROPORCION_VALIDACION = 0.15
PROPORCION_ESCONDIDA = 0.20
MIN_POSITIVOS_EVALUABLE = 2


@dataclass
class CasoEvaluacion:
    usuario: UsuarioSintetico
    historia: list[tuple[str, str]]  # interacciones visibles para el recomendador
    relevantes: dict[str, int]  # nombre_cientifico escondido → relevancia (2 favorito, 1 me gusta)


@dataclass
class Division:
    entrenamiento: list[UsuarioSintetico]
    validacion: list[CasoEvaluacion]
    prueba: list[CasoEvaluacion]
    no_evaluables: dict[str, int] = field(default_factory=dict)  # por conjunto


def positivos(interacciones: list[tuple[str, str]]) -> dict[str, int]:
    """Dinosaurios con me gusta o favorito y su relevancia."""
    relevancia: dict[str, int] = {}
    for nombre, tipo in interacciones:
        if tipo == "favorito":
            relevancia[nombre] = 2
        elif tipo == "me_gusta":
            relevancia.setdefault(nombre, 1)
    return relevancia


def esconder(usuario: UsuarioSintetico, rng: np.random.Generator) -> CasoEvaluacion | None:
    marcados = positivos(usuario.interacciones)
    if len(marcados) < MIN_POSITIVOS_EVALUABLE:
        return None
    nombres = sorted(marcados)
    n = max(1, round(PROPORCION_ESCONDIDA * len(nombres)))
    escondidos = {nombres[i] for i in rng.choice(len(nombres), size=n, replace=False)}
    return CasoEvaluacion(
        usuario=usuario,
        historia=[(nombre, tipo) for nombre, tipo in usuario.interacciones if nombre not in escondidos],
        relevantes={nombre: marcados[nombre] for nombre in sorted(escondidos)},
    )


def dividir(usuarios: list[UsuarioSintetico], semilla: int = SEMILLA) -> Division:
    rng = np.random.default_rng(semilla)
    orden = rng.permutation(len(usuarios))
    n_entrenamiento = round(PROPORCION_ENTRENAMIENTO * len(usuarios))
    n_validacion = round(PROPORCION_VALIDACION * len(usuarios))
    conjuntos = {
        "entrenamiento": [usuarios[i] for i in orden[:n_entrenamiento]],
        "validacion": [usuarios[i] for i in orden[n_entrenamiento : n_entrenamiento + n_validacion]],
        "prueba": [usuarios[i] for i in orden[n_entrenamiento + n_validacion :]],
    }
    casos: dict[str, list[CasoEvaluacion]] = {}
    no_evaluables: dict[str, int] = {}
    for nombre in ("validacion", "prueba"):
        resultado = [esconder(u, rng) for u in conjuntos[nombre]]
        casos[nombre] = [c for c in resultado if c is not None]
        no_evaluables[nombre] = sum(c is None for c in resultado)
    return Division(
        entrenamiento=conjuntos["entrenamiento"],
        validacion=casos["validacion"],
        prueba=casos["prueba"],
        no_evaluables=no_evaluables,
    )
