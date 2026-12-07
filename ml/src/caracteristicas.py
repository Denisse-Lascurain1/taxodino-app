"""Entradas de las dos torres (docs/ml/index.md, «Entradas del modelo»).

Torre de dinosaurio: grupo (con «sin grupo»), épocas (multi-hot: su periodo o las dos de `entre`),
dieta en 4 categorías (con «desconocida», nunca imputada), si la dieta está confirmada, y continentes
(con «sin continente»). El id del dinosaurio se agrega dentro del modelo.

Torre de usuario: cuestionario multi-hot (grupo, dieta, periodo, región) y si respondió algo; el
historial se combina dentro del modelo con los embeddings de los dinosaurios.

`backend/app/recomendador/torre_usuario.py` repite en Python puro la parte de la torre de usuario: si
cambia el orden o el contenido de las entradas aquí, se cambia allá (lo comprueba
`tests/test_modelo.py`).
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

import numpy as np

from src.catalogo import DIETAS, Catalogo

# Pesos de las señales (docs/ml/index.md). «No me interesa» es un negativo explícito.
PESOS_SENAL = {"vista": 1.0, "busqueda": 2.0, "me_gusta": 4.0, "favorito": 5.0}
PESO_NO_ME_INTERESA = 3.0
PREGUNTAS = ("grupo", "dieta", "periodo", "region")
ABLACIONES = ("grupo", "dieta")  # variables que se pueden quitar de las dos torres


@dataclass(frozen=True)
class Vocabulario:
    grupos: tuple[str, ...]
    dietas: tuple[str, ...]
    epocas: tuple[str, ...]
    continentes: tuple[str, ...]

    @classmethod
    def de_catalogo(cls, catalogo: Catalogo) -> "Vocabulario":
        return cls(catalogo.grupos, DIETAS, catalogo.epocas, catalogo.continentes)

    def opciones(self, pregunta: str) -> tuple[str, ...]:
        return {
            "grupo": self.grupos,
            "dieta": self.dietas,
            "periodo": self.epocas,
            "region": self.continentes,
        }[pregunta]

    def a_dict(self) -> dict[str, list[str]]:
        return {pregunta: list(self.opciones(pregunta)) for pregunta in PREGUNTAS}


def _bloques(partes: list[tuple[str, int]]) -> dict[str, slice]:
    bloques, inicio = {}, 0
    for nombre, tamano in partes:
        bloques[nombre] = slice(inicio, inicio + tamano)
        inicio += tamano
    return bloques


def columnas_dinosaurio(vocab: Vocabulario) -> dict[str, slice]:
    return _bloques(
        [
            ("grupo", len(vocab.grupos) + 1),  # + sin grupo
            ("epoca", len(vocab.epocas)),
            ("dieta", len(vocab.dietas) + 2),  # + desconocida + confirmada
            ("continente", len(vocab.continentes) + 1),  # + sin continente
        ]
    )


def columnas_cuestionario(vocab: Vocabulario) -> dict[str, slice]:
    return _bloques([(p, len(vocab.opciones(p))) for p in PREGUNTAS] + [("respondio", 1)])


def caracteristicas_dinosaurios(catalogo: Catalogo, vocab: Vocabulario) -> np.ndarray:
    cols = columnas_dinosaurio(vocab)
    x = np.zeros((len(catalogo), cols["continente"].stop), dtype=np.float32)
    for d in catalogo.dinosaurios:
        fila = x[d.indice]
        g = vocab.grupos.index(d.grupo) if d.grupo in vocab.grupos else len(vocab.grupos)
        fila[cols["grupo"].start + g] = 1.0
        for epoca in d.epocas:
            fila[cols["epoca"].start + vocab.epocas.index(epoca)] = 1.0
        inicio = cols["dieta"].start
        fila[inicio + (vocab.dietas.index(d.dieta) if d.dieta else len(vocab.dietas))] = 1.0
        if d.nivel_dieta == "confirmada":
            fila[inicio + len(vocab.dietas) + 1] = 1.0
        inicio = cols["continente"].start
        for continente in d.continentes:
            fila[inicio + vocab.continentes.index(continente)] = 1.0
        if not d.continentes:
            fila[inicio + len(vocab.continentes)] = 1.0
    return x


def vector_cuestionario(cuestionario: Mapping[str, Iterable[str]], vocab: Vocabulario) -> np.ndarray:
    """Multi-hot por pregunta; los valores que no están en el vocabulario se ignoran."""
    partes = []
    for pregunta in PREGUNTAS:
        elegidos = set(cuestionario.get(pregunta) or ())
        partes.append([1.0 if o in elegidos else 0.0 for o in vocab.opciones(pregunta)])
    respondio = any(any(p) for p in partes)
    return np.array([v for p in partes for v in p] + [float(respondio)], dtype=np.float32)


def quitar(sin: Iterable[str], vocab: Vocabulario) -> tuple[np.ndarray, np.ndarray]:
    """Máscaras (1 = se usa) de las columnas de dinosaurio y de cuestionario para una ablación."""
    cols_d, cols_c = columnas_dinosaurio(vocab), columnas_cuestionario(vocab)
    mascara_d = np.ones(cols_d["continente"].stop, dtype=np.float32)
    mascara_c = np.ones(cols_c["respondio"].stop, dtype=np.float32)
    for variable in sin:
        if variable not in ABLACIONES:
            raise ValueError(f"Ablación desconocida: {variable}")
        mascara_d[cols_d[variable]] = 0.0
        mascara_c[cols_c[variable]] = 0.0
    return mascara_d, mascara_c


def pesos_historia(
    interacciones: Iterable[tuple[str, str]], indice: Mapping[str, int]
) -> tuple[dict[int, float], set[int]]:
    """Positivos (dinosaurio → mayor peso de sus señales) y negativos (no me interesa).

    Un dinosaurio con «no me interesa» no cuenta como positivo aunque se haya visto."""
    positivos: dict[int, float] = {}
    negativos: set[int] = set()
    for nombre, tipo in interacciones:
        i = indice.get(nombre)
        if i is None:
            continue
        if tipo == "no_me_interesa":
            negativos.add(i)
        elif tipo in PESOS_SENAL:
            positivos[i] = max(positivos.get(i, 0.0), PESOS_SENAL[tipo])
    for i in negativos:
        positivos.pop(i, None)
    return positivos, negativos


def excluidos(interacciones: Iterable[tuple[str, str]], indice: Mapping[str, int]) -> set[int]:
    """Lo que la app no vuelve a recomendar: favoritos, me gusta y no me interesa (ADR-0015)."""
    return {
        indice[n] for n, t in interacciones if t in ("me_gusta", "favorito", "no_me_interesa") and n in indice
    }
