"""Cómo se muestran en la app los datos incompletos o inferidos (ADR-0010).

Funciones puras: las usarán los esquemas de respuesta de la API (v0.3.0) para que la app reciba el
texto listo y no repita estas reglas. Nunca inventan datos: solo dan forma a lo que hay en la base.
"""

from typing import Any

SUFIJO_DIETA_INFERIDA = " (inferida por su grupo)"

# Detalle de una dieta carnívora según el valor original de PBDB (`fuentes.dieta.valor_original`).
# La categoría ("Carnívoro") no cambia: es la que usan los filtros, los gustos y el modelo.
DETALLE_CARNIVORO = {"insectivore": "insectívoro", "piscivore": "piscívoro"}


def texto_periodo(periodo: str | None, fuentes: dict[str, Any] | None) -> str | None:
    """'Jurásico Superior'; si no hay época única pero sí extremos en fuentes, 'Entre X y Y'."""
    if periodo:
        return periodo
    entre = ((fuentes or {}).get("periodo") or {}).get("entre")
    if entre and len(entre) == 2:
        return f"Entre {entre[0]} y {entre[1]}"
    return None


def texto_dieta(dieta: str | None, fuentes: dict[str, Any] | None) -> str | None:
    """'Herbívoro' si PBDB la registró en el género.

    'Herbívoro (inferida por su grupo)' si la hereda de un clado superior. Si PBDB precisa que un
    carnívoro es insectívoro o piscívoro: 'Carnívoro (insectívoro)', 'Carnívoro (piscívoro e
    insectívoro)'.
    """
    if not dieta:
        return None
    info = (fuentes or {}).get("dieta") or {}
    inferida = info.get("nivel") == "inferida por clado"
    terminos = [t.strip() for t in (info.get("valor_original") or "").split(",")]
    detalles = [DETALLE_CARNIVORO[t] for t in terminos if t in DETALLE_CARNIVORO]
    if dieta != "Carnívoro" or not detalles:
        return dieta + SUFIJO_DIETA_INFERIDA if inferida else dieta
    detalle = " e ".join(detalles)
    return f"{dieta} ({detalle}; inferida por su grupo)" if inferida else f"{dieta} ({detalle})"


NOTA_SIN_DIETA = (
    "La Paleobiology Database no registra su dieta, ni la de ningún grupo al que pertenece."
)
NOTA_SIN_DIETA_SAUROPODOMORFO = (
    "Para los primeros sauropodomorfos se discute si eran herbívoros u omnívoros; la Paleobiology "
    "Database no registra su dieta."
)


def nota_dieta(dieta: str | None, grupo: str | None) -> str | None:
    """Nota de la ficha cuando no hay dieta.

    La app muestra «Dieta: Sin datos confiables» y esta nota en lugar de ocultar el campo. La dieta
    sigue vacía: no se infiere ni se toma de fuentes sin referencia."""
    if dieta:
        return None
    return NOTA_SIN_DIETA_SAUROPODOMORFO if grupo == "sauropodomorfo" else NOTA_SIN_DIETA


def ficha_completa(
    *,
    descripcion: str | None,
    tiene_imagen: bool,
    grupo: str | None,
    periodo: str | None,
    dieta: str | None,
    longitud_m: float | None,
    peso_kg: float | None,
    altura_m: float | None,
) -> bool:
    """Indicador visual, nunca un filtro: la app muestra todos los dinosaurios.

    Completa = descripción, imagen libre, grupo, periodo, dieta y al menos una medida.
    Es la misma definición que usa `data/clean/reporte_limpieza.md`.
    """
    return bool(
        descripcion
        and tiene_imagen
        and grupo
        and periodo
        and dieta
        and any(m is not None for m in (longitud_m, peso_kg, altura_m))
    )
