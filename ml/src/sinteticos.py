"""Usuarios sintéticos para entrenar y evaluar el recomendador (ADR-0021).

Viven solo en archivos (ml/data/, fuera de git); nunca se guardan en la base. Se generan con reglas
explícitas y una semilla fija a partir de los dinosaurios reales del catálogo. Las reglas están
explicadas en docs/ml/datos-sinteticos.md; si cambian aquí, se cambian allá.

Cada usuario tiene:

- un **gusto real** (oculto al modelo): 1–2 grupos, 1–2 épocas, y a veces un continente y una dieta,
  siempre combinaciones que existen en el catálogo;
- dos rasgos que el cuestionario no recoge: **afinidad por los conocidos** (dinosaurios con medidas en
  Wikidata) y **curiosidad** (vistas al azar);
- un **cuestionario declarado** imperfecto (a veces no lo responde, deja preguntas o se equivoca);
- **interacciones** que siguen el flujo de la app: vistas, búsquedas, me gusta, favoritos y no me
  interesa.
"""

from collections import Counter
from dataclasses import asdict, dataclass, field

import numpy as np

from src.catalogo import DIETAS, Catalogo, Dinosaurio

SEMILLA = 42
N_USUARIOS = 2000
MIN_DINOS_COMBINACION = 3  # una combinación «existe» si tiene al menos 3 dinosaurios
MAX_VALORES_POR_PREGUNTA = 5  # como la API (ADR-0009)

# Peso de cada parte del gusto real en la afinidad de un usuario por un dinosaurio.
PESO_GRUPO = 2.0
PESO_EPOCA = 1.0
PESO_REGION = 1.0
PESO_DIETA = 1.0
RUIDO_AFINIDAD = 0.5  # desviación del ruido propio de cada par usuario–dinosaurio
TEMPERATURA_VISTAS = 1.0  # con 0.5 el 81 % de las vistas eran de sus grupos: poco realista
UMBRAL_ME_GUSTA = 3.0  # afinidad con 50 % de «me gusta»; con 2.5 le gustaba el 69 % de lo que veía
PENDIENTE_ME_GUSTA = 2.0
PROB_FAVORITO = 0.35  # de los que le gustan
PROB_BUSQUEDA = 0.15  # de los que vio
PROB_NO_ME_INTERESA = 0.30  # de los que vio, no le gustaron y no son de sus grupos

TIPOS = ("vista", "busqueda", "me_gusta", "favorito", "no_me_interesa")


@dataclass
class UsuarioSintetico:
    id: str
    es_sintetico: bool
    cuestionario: dict[str, list[str]]  # lo que declaró: grupo, dieta, periodo, region
    gusto_real: dict[str, list[str]]  # lo que de verdad le gusta (no lo ve el modelo)
    afinidad_conocidos: float
    curiosidad: float
    interacciones: list[tuple[str, str]] = field(default_factory=list)  # (nombre_cientifico, tipo), en orden


def _sortear(rng: np.random.Generator, conteos: Counter, n: int) -> list[str]:
    """`n` valores distintos, con probabilidad proporcional a la raíz de cuántos dinosaurios tienen:
    los grupos grandes salen más, pero los pequeños también salen."""
    valores = sorted(conteos)
    if not valores:
        return []
    pesos = np.sqrt(np.array([conteos[v] for v in valores], dtype=float))
    elegidos = rng.choice(len(valores), size=min(n, len(valores)), replace=False, p=pesos / pesos.sum())
    return [valores[i] for i in sorted(elegidos)]


def _existentes(dinos: list[Dinosaurio], atributo) -> Counter:  # noqa: ANN001
    conteo: Counter = Counter()
    for d in dinos:
        for valor in atributo(d):
            conteo[valor] += 1
    return Counter({v: n for v, n in conteo.items() if n >= MIN_DINOS_COMBINACION})


def gusto_real(rng: np.random.Generator, catalogo: Catalogo) -> dict[str, list[str]]:
    """Grupos primero; épocas, continente y dieta solo entre los que existen para esos grupos."""
    grupos_conteo = Counter(d.grupo for d in catalogo.dinosaurios if d.grupo)
    grupos = _sortear(rng, grupos_conteo, 1 if rng.random() < 0.6 else 2)
    suyos = [d for d in catalogo.dinosaurios if d.grupo in grupos]
    epocas = _sortear(rng, _existentes(suyos, lambda d: d.epocas), 1 if rng.random() < 0.6 else 2)
    de_sus_epocas = [d for d in suyos if set(d.epocas) & set(epocas)]
    region = (
        _sortear(rng, _existentes(de_sus_epocas, lambda d: d.continentes), 1) if rng.random() < 0.4 else []
    )
    # La dieta nunca es «desconocida»: no es una opción del cuestionario, solo un estado del dato.
    dieta = (
        _sortear(rng, _existentes(suyos, lambda d: [d.dieta] if d.dieta else []), 1)
        if rng.random() < 0.3
        else []
    )
    return {"grupo": grupos, "periodo": epocas, "region": region, "dieta": dieta}


def cuestionario_declarado(
    rng: np.random.Generator, real: dict[str, list[str]], catalogo: Catalogo
) -> dict[str, list[str]]:
    """El 15 % no lo responde. Si lo responde, cada pregunta con gusto real se contesta con 80 %; a veces
    agrega un valor de más (15 %) o deja fuera uno (10 %, si eligió varios)."""
    vacio: dict[str, list[str]] = {"grupo": [], "dieta": [], "periodo": [], "region": []}
    if rng.random() < 0.15:
        return vacio
    opciones = {
        "grupo": list(catalogo.grupos),
        "periodo": list(catalogo.epocas),
        "region": list(catalogo.continentes),
        "dieta": list(DIETAS),
    }
    declarado = dict(vacio)
    for pregunta, valores in real.items():
        if not valores or rng.random() >= 0.8:
            continue
        elegidos = list(valores)
        if len(elegidos) > 1 and rng.random() < 0.10:
            elegidos.pop(int(rng.integers(len(elegidos))))
        otros = [v for v in opciones[pregunta] if v not in elegidos]
        if otros and rng.random() < 0.15:
            elegidos.append(otros[int(rng.integers(len(otros)))])
        declarado[pregunta] = sorted(elegidos)[:MAX_VALORES_POR_PREGUNTA]
    return declarado


def afinidades(
    rng: np.random.Generator, real: dict[str, list[str]], conocidos: float, catalogo: Catalogo
) -> np.ndarray:
    grupos, epocas = set(real["grupo"]), set(real["periodo"])
    region, dieta = set(real["region"]), set(real["dieta"])
    base = np.array(
        [
            PESO_GRUPO * (d.grupo in grupos)
            + PESO_EPOCA * bool(set(d.epocas) & epocas)
            + PESO_REGION * bool(set(d.continentes) & region)
            + PESO_DIETA * (d.dieta in dieta)
            + conocidos * d.tiene_medidas
            for d in catalogo.dinosaurios
        ]
    )
    return base + rng.normal(0.0, RUIDO_AFINIDAD, size=len(catalogo))


def interacciones(
    rng: np.random.Generator,
    afinidad: np.ndarray,
    curiosidad: float,
    grupos: set[str],
    catalogo: Catalogo,
) -> list[tuple[str, str]]:
    """Vistas según la afinidad (con algo de curiosidad); luego búsqueda, me gusta, favorito y no me
    interesa sobre lo visto. Me gusta y favorito nunca conviven con no me interesa (como en la app)."""
    n_vistas = int(np.clip(round(rng.lognormal(np.log(25), 0.7)), 3, 150))
    probabilidades = np.exp((afinidad - afinidad.max()) / TEMPERATURA_VISTAS)
    probabilidades /= probabilidades.sum()
    eventos: list[tuple[str, str]] = []
    vistos: list[int] = []
    for _ in range(n_vistas):
        if rng.random() < curiosidad:
            i = int(rng.integers(len(catalogo)))
        else:
            i = int(rng.choice(len(catalogo), p=probabilidades))
        nombre = catalogo.dinosaurios[i].nombre_cientifico
        eventos.append((nombre, "vista"))
        if i in vistos:
            continue
        vistos.append(i)
        if rng.random() < PROB_BUSQUEDA:
            eventos.append((nombre, "busqueda"))
        p_me_gusta = 1.0 / (1.0 + np.exp(-PENDIENTE_ME_GUSTA * (afinidad[i] - UMBRAL_ME_GUSTA)))
        if rng.random() < p_me_gusta:
            eventos.append((nombre, "me_gusta"))
            if rng.random() < PROB_FAVORITO:
                eventos.append((nombre, "favorito"))
        elif catalogo.dinosaurios[i].grupo not in grupos and rng.random() < PROB_NO_ME_INTERESA:
            eventos.append((nombre, "no_me_interesa"))
    return eventos


def generar(
    catalogo: Catalogo, n_usuarios: int = N_USUARIOS, semilla: int = SEMILLA
) -> list[UsuarioSintetico]:
    rng = np.random.default_rng(semilla)
    usuarios = []
    for numero in range(1, n_usuarios + 1):
        real = gusto_real(rng, catalogo)
        declarado = cuestionario_declarado(rng, real, catalogo)
        conocidos = float(rng.choice([0.0, 0.5, 1.0]))
        curiosidad = float(rng.uniform(0.10, 0.20))
        afinidad = afinidades(rng, real, conocidos, catalogo)
        usuarios.append(
            UsuarioSintetico(
                id=f"sint_{numero:04d}",
                es_sintetico=True,
                cuestionario=declarado,
                gusto_real=real,
                afinidad_conocidos=conocidos,
                curiosidad=round(curiosidad, 4),
                interacciones=interacciones(rng, afinidad, curiosidad, set(real["grupo"]), catalogo),
            )
        )
    return usuarios


def como_dict(usuario: UsuarioSintetico) -> dict:
    return asdict(usuario)


def desde_dict(datos: dict) -> UsuarioSintetico:
    """Inverso de `como_dict` (para leer ml/data/usuarios_sinteticos.jsonl)."""
    return UsuarioSintetico(
        **{**datos, "interacciones": [(nombre, tipo) for nombre, tipo in datos["interacciones"]]}
    )
