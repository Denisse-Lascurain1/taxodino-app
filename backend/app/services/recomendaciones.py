"""Recomendaciones (ADR-0015).

`recomendar_por_gustos` es la recomendación "Según tus gustos" de la v0.4.0. Está pensada para
seguir usándose en la v0.5.0:

- como **línea base** contra la que se evalúa la red neuronal (por eso es determinista y excluye lo
  mismo que `/recomendaciones`: favoritos, me gusta y no me interesa), y
- como **respaldo** para usuarios con pocos datos.

Las funciones `gustos_cambiaron` y `senal_cambio` son el punto de enganche para recalcular las
recomendaciones del modelo en la v0.5.0; por ahora no hacen nada.
"""

from dataclasses import dataclass
from typing import Literal

from sqlalchemy import Integer, String, and_, case, cast, exists, func, literal, or_, select
from sqlalchemy.orm import Session

from app.models import (
    Dieta,
    Dinosaurio,
    Favorito,
    Imagen,
    Interaccion,
    Pais,
    Periodo,
    RegistroFosil,
    Usuario,
)
from app.models.recomendaciones import TIPOS_ESTADO
from app.schemas.perfil import Gustos

MAX_RECOMENDACIONES = 20

PLURAL_GRUPO = {
    "teropodo": "los terópodos",
    "ave": "las aves primitivas",
    "sauropodomorfo": "los sauropodomorfos",
    "ornitopodo": "los ornitópodos",
    "ceratopsio": "los ceratopsios",
    "paquicefalosaurio": "los paquicefalosaurios",
    "estegosaurio": "los estegosaurios",
    "anquilosaurio": "los anquilosaurios",
    "ornitisquio_basal": "los ornitisquios basales",
}
ADJETIVO_DIETA = {"Carnívoro": "carnívoros", "Herbívoro": "herbívoros", "Omnívoro": "omnívoros"}


@dataclass
class Recomendado:
    dinosaurio: Dinosaurio
    puntuacion: float  # de 0 a 1: fracción de las preguntas respondidas que coinciden
    explicacion: str


Base = Literal["gustos", "fichas_completas"]


# --- Punto de enganche del modelo (v0.5.0) -----------------------------------------------------


def gustos_cambiaron(usuario_id: int) -> None:  # noqa: ARG001
    return None


def senal_cambio(usuario_id: int) -> None:  # noqa: ARG001
    return None


# --- Según tus gustos ------------------------------------------------------------------------


def ids_excluidos(sesion: Session, usuario: Usuario) -> set[int]:
    """Lo que el usuario ya marcó: favoritos, me gusta y no me interesa."""
    marcados = set(
        sesion.scalars(
            select(Interaccion.dinosaurio_id).where(
                Interaccion.usuario_id == usuario.id, Interaccion.tipo.in_(TIPOS_ESTADO)
            )
        )
    )
    favoritos = set(
        sesion.scalars(select(Favorito.dinosaurio_id).where(Favorito.usuario_id == usuario.id))
    )
    return marcados | favoritos


def _ficha_completa_sql():  # noqa: ANN202
    """La misma definición que `presentacion.ficha_completa`, en SQL, para ordenar en la base."""
    tiene_imagen = exists(
        select(Imagen.id).where(Imagen.dinosaurio_id == Dinosaurio.id, Imagen.es_principal)
    )
    return and_(
        Dinosaurio.descripcion.is_not(None),
        tiene_imagen,
        Dinosaurio.grupo.is_not(None),
        Dinosaurio.periodo_id.is_not(None),
        Dinosaurio.dieta_id.is_not(None),
        or_(
            Dinosaurio.longitud_m.is_not(None),
            Dinosaurio.peso_kg.is_not(None),
            Dinosaurio.altura_m.is_not(None),
        ),
    )


def _uno_si(condicion) -> object:  # noqa: ANN001
    return case((condicion, literal(1)), else_=literal(0))


def recomendar_por_gustos(
    sesion: Session,
    gustos: Gustos,
    excluir_ids: set[int] | frozenset[int] = frozenset(),
    limite: int = 10,
) -> tuple[Base, list[Recomendado]]:
    """Dinosaurios que coinciden con más respuestas del cuestionario.

    Puntuación = coincidencias / preguntas respondidas (grupo, dieta, periodo, región).
    Desempate fijo: ficha completa primero y luego por nombre, para que el resultado sea
    reproducible.
    Sin cuestionario: dinosaurios con ficha completa, en un orden que cambia cada día.
    """
    limite = max(1, min(limite, MAX_RECOMENDACIONES))
    excluir = list(excluir_ids)
    filtro_excluir = [Dinosaurio.id.not_in(excluir)] if excluir else []
    respondidas = [t for t in ("grupo", "dieta", "periodo", "region") if getattr(gustos, t)]

    if not respondidas:
        orden_del_dia = func.md5(cast(Dinosaurio.id, String) + cast(func.current_date(), String))
        dinos = sesion.scalars(
            select(Dinosaurio)
            .where(_ficha_completa_sql(), *filtro_excluir)
            .order_by(orden_del_dia)
            .limit(limite)
        ).unique()
        return "fichas_completas", [
            Recomendado(d, 0.0, "Tiene la ficha completa: un buen punto de partida.") for d in dinos
        ]

    coincide = {
        "grupo": Dinosaurio.grupo.in_(gustos.grupo) if gustos.grupo else literal(False),
        "dieta": Dinosaurio.dieta.has(Dieta.nombre.in_(gustos.dieta))
        if gustos.dieta
        else literal(False),
        "periodo": Dinosaurio.periodo.has(Periodo.nombre.in_(gustos.periodo))
        if gustos.periodo
        else literal(False),
        "region": exists(
            select(RegistroFosil.id)
            .join(Pais, Pais.id == RegistroFosil.pais_id)
            .where(
                RegistroFosil.dinosaurio_id == Dinosaurio.id,
                or_(Pais.iso.in_(gustos.region), Pais.continente.in_(gustos.region)),
            )
        )
        if gustos.region
        else literal(False),
    }
    columnas = {t: _uno_si(coincide[t]).label(f"c_{t}") for t in respondidas}
    total = sum(columnas.values(), literal(0)).cast(Integer)
    completa = _uno_si(_ficha_completa_sql())
    filas = sesion.execute(
        select(Dinosaurio, total.label("total"), *columnas.values())
        .where(or_(*[coincide[t] for t in respondidas]), *filtro_excluir)
        .order_by(total.desc(), completa.desc(), Dinosaurio.nombre)
        .limit(limite)
    ).unique()

    resultado = []
    for fila in filas:
        d = fila[0]
        coincidencias = {t for t in respondidas if getattr(fila, f"c_{t}") == 1}
        resultado.append(
            Recomendado(
                d,
                round(fila.total / len(respondidas), 3),
                explicar(d, coincidencias, gustos.region),
            )
        )
    return "gustos", resultado


def explicar(d: Dinosaurio, coincidencias: set[str], regiones: list[str]) -> str:
    """'Porque te gustan los terópodos carnívoros del Cretácico Superior.'

    Solo menciona lo que coincide con el cuestionario.
    """
    grupo = PLURAL_GRUPO.get(str(d.grupo)) if "grupo" in coincidencias and d.grupo else None
    dieta = ADJETIVO_DIETA.get(d.dieta.nombre) if "dieta" in coincidencias and d.dieta else None
    if grupo and dieta:
        sujeto = f"{grupo} {dieta}"
    elif grupo:
        sujeto = grupo
    elif dieta:
        sujeto = f"los {dieta}"
    else:
        sujeto = "los dinosaurios"
    partes = [f"Porque te gustan {sujeto}"]
    if "periodo" in coincidencias and d.periodo:
        partes.append(f"del {d.periodo.nombre}")
    if "region" in coincidencias:
        partes.append("de " + (_region_coincidente(d, regiones) or "las regiones que elegiste"))
    return " ".join(partes) + "."


def _region_coincidente(d: Dinosaurio, regiones: list[str]) -> str | None:
    """Nombre del primer país o continente elegido donde hay hallazgos de este dinosaurio."""
    for registro in d.registros_fosiles:
        pais = registro.pais
        if pais is None:
            continue
        if pais.continente in regiones:
            return pais.continente
        if pais.iso in regiones:
            return pais.nombre
    return None
