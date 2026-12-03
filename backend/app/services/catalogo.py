"""Catálogo de dinosaurios: listado con filtros, detalle, búsqueda difusa y catálogos.

Solo lee la base de datos: nunca consulta fuentes externas.
"""

from typing import Literal

from fastapi import HTTPException, status
from sqlalchemy import Float, and_, bindparam, case, distinct, exists, func, literal, select
from sqlalchemy.orm import Session

from app.models import (
    NOMBRES_GRUPO,
    Curiosidad,
    Dieta,
    Dinosaurio,
    Favorito,
    Imagen,
    Interaccion,
    Pais,
    Periodo,
    RegistroFosil,
    TipoInteraccion,
    Usuario,
)
from app.schemas.catalogos import (
    Creditos,
    DietaSalida,
    FuenteCredito,
    GrupoSalida,
    LicenciaImagenes,
    PaisSalida,
    PeriodoSalida,
)
from app.schemas.dinosaurios import (
    CuriosidadSalida,
    DinosaurioDetalle,
    DinosaurioResumen,
    ImagenSalida,
    Medidas,
    MiEstado,
    PaisHallazgo,
    ResultadoBusqueda,
)
from app.services.presentacion import ficha_completa, nota_dieta, texto_dieta, texto_periodo

Orden = Literal["nombre", "antiguedad"]
NO_ENCONTRADO = "Dinosaurio no encontrado."

# Búsqueda difusa (ADR-0013).
UMBRAL_BUSQUEDA = 0.3
BONO_PREFIJO = 0.3
MAX_RESULTADOS_BUSQUEDA = 20
# Una coincidencia por nombre de especie ("rex") pesa un poco menos que una por nombre del género.
FACTOR_ESPECIE = 0.95


def resumen(d: Dinosaurio) -> dict:
    """Campos comunes de listado, detalle y búsqueda, con las reglas de presentación (ADR-0010)."""
    imagen = d.imagen_principal
    periodo = d.periodo.nombre if d.periodo else None
    dieta = d.dieta.nombre if d.dieta else None
    grupo = str(d.grupo) if d.grupo else None
    return {
        "id": d.id,
        "nombre": d.nombre,
        "grupo": grupo,
        "grupo_nombre": NOMBRES_GRUPO.get(grupo) if grupo else None,
        "periodo_texto": texto_periodo(periodo, d.fuentes),
        "dieta_texto": texto_dieta(dieta, d.fuentes),
        "miniatura": (imagen.miniatura or imagen.url) if imagen else None,
        "imagen_ancho": imagen.ancho if imagen else None,
        "imagen_alto": imagen.alto if imagen else None,
        "imagen_tipo": imagen.tipo if imagen else None,
        "silueta": grupo or "generica",
        "ficha_completa": ficha_completa(
            descripcion=d.descripcion,
            tiene_imagen=imagen is not None,
            grupo=grupo,
            periodo=periodo,
            dieta=dieta,
            longitud_m=d.longitud_m,
            peso_kg=d.peso_kg,
            altura_m=d.altura_m,
        ),
    }


def listar(
    sesion: Session,
    *,
    pagina: int,
    por_pagina: int,
    grupo: str | None = None,
    periodo: str | None = None,
    dieta: str | None = None,
    pais: str | None = None,
    continente: str | None = None,
    orden: Orden = "nombre",
) -> tuple[list[DinosaurioResumen], int]:
    """Todos los dinosaurios (ADR-0010: la ficha completa no filtra), con filtros opcionales."""
    condiciones = []
    if grupo:
        condiciones.append(Dinosaurio.grupo == grupo)
    if periodo:
        condiciones.append(Dinosaurio.periodo.has(Periodo.nombre == periodo))
    if dieta:
        condiciones.append(Dinosaurio.dieta.has(Dieta.nombre == dieta))
    if pais or continente:
        filtro_pais = Pais.iso == pais.upper() if pais else Pais.continente == continente
        condiciones.append(
            exists(
                select(RegistroFosil.id)
                .join(Pais, Pais.id == RegistroFosil.pais_id)
                .where(RegistroFosil.dinosaurio_id == Dinosaurio.id, filtro_pais)
            )
        )
    total = sesion.scalar(select(func.count(Dinosaurio.id)).where(*condiciones)) or 0
    consulta = select(Dinosaurio).where(*condiciones)
    if orden == "antiguedad":
        consulta = consulta.outerjoin(Periodo, Periodo.id == Dinosaurio.periodo_id).order_by(
            Periodo.inicio_ma.desc().nulls_last(), Dinosaurio.nombre
        )
    else:
        consulta = consulta.order_by(Dinosaurio.nombre)
    dinos = sesion.scalars(consulta.offset((pagina - 1) * por_pagina).limit(por_pagina)).unique()
    return [DinosaurioResumen(**resumen(d)) for d in dinos], total


def obtener(sesion: Session, dinosaurio_id: int) -> Dinosaurio:
    dino = sesion.get(Dinosaurio, dinosaurio_id)
    if dino is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NO_ENCONTRADO)
    return dino


def mi_estado(sesion: Session, usuario: Usuario, dinosaurio_id: int) -> MiEstado:
    tipos = set(
        sesion.scalars(
            select(Interaccion.tipo).where(
                Interaccion.usuario_id == usuario.id,
                Interaccion.dinosaurio_id == dinosaurio_id,
                Interaccion.tipo.in_([TipoInteraccion.ME_GUSTA, TipoInteraccion.NO_ME_INTERESA]),
            )
        )
    )
    favorito = sesion.get(Favorito, (usuario.id, dinosaurio_id)) is not None
    return MiEstado(
        favorito=favorito,
        me_gusta=TipoInteraccion.ME_GUSTA in tipos,
        no_me_interesa=TipoInteraccion.NO_ME_INTERESA in tipos,
    )


def detalle(sesion: Session, dinosaurio_id: int, usuario: Usuario | None) -> DinosaurioDetalle:
    d = obtener(sesion, dinosaurio_id)
    imagen = d.imagen_principal
    curiosidades = sesion.scalars(
        select(Curiosidad).where(Curiosidad.dinosaurio_id == d.id).order_by(Curiosidad.id)
    )
    paises = sesion.execute(
        select(Pais.iso, Pais.nombre, func.count(RegistroFosil.id))
        .join(RegistroFosil, RegistroFosil.pais_id == Pais.id)
        .where(RegistroFosil.dinosaurio_id == d.id)
        .group_by(Pais.iso, Pais.nombre)
        .order_by(func.count(RegistroFosil.id).desc(), Pais.nombre)
    ).all()
    return DinosaurioDetalle(
        **resumen(d),
        nombre_cientifico=d.nombre_cientifico,
        especie_tipo=d.especie_tipo,
        especies=list(d.especies or []),
        descripcion=d.descripcion,
        fuente_descripcion=d.fuente_descripcion,
        dieta_nota=nota_dieta(
            d.dieta.nombre if d.dieta else None, str(d.grupo) if d.grupo else None
        ),
        medidas=Medidas(longitud_m=d.longitud_m, peso_kg=d.peso_kg, altura_m=d.altura_m),
        descubridor=d.descubridor,
        anio_descubrimiento=d.anio_descubrimiento,
        imagen=ImagenSalida(
            url=imagen.url,
            miniatura=imagen.miniatura,
            miniatura_grande=imagen.miniatura_grande,
            ancho=imagen.ancho,
            alto=imagen.alto,
            tipo=imagen.tipo,
            autor=imagen.autor,
            licencia=imagen.licencia,
            url_fuente=imagen.url_fuente,
        )
        if imagen
        else None,
        curiosidades=[CuriosidadSalida(texto=c.texto, fuente=c.fuente) for c in curiosidades],
        paises=[PaisHallazgo(iso=iso, nombre=nombre, registros=n) for iso, nombre, n in paises],
        url_pbdb=f"https://paleobiodb.org/classic/basicTaxonInfo?taxon_no={d.pbdb_id}"
        if d.pbdb_id
        else None,
        url_wikidata=f"https://www.wikidata.org/wiki/{d.wikidata_id}" if d.wikidata_id else None,
        mi_estado=mi_estado(sesion, usuario, d.id) if usuario else None,
    )


# --- Búsqueda difusa (ADR-0013) ---------------------------------------------------------------


def buscar(sesion: Session, q: str) -> list[ResultadoBusqueda]:
    """Hasta 20 dinosaurios ordenados por parecido con `q`, tolerando errores de ortografía.

    Se comparan las formas normalizadas (`normalizar_nombre`: sin acentos, y→i, sin letras dobles)
    del nombre del género y de sus especies (`texto_busqueda`: "Tyrannosaurus rex, T. rex"), con la
    mayor de `similarity` y `word_similarity`, más un bono si el nombre empieza por `q`. Las
    coincidencias por especie pesan un poco menos que las del nombre del género.
    """
    nombre_n = func.normalizar_nombre(Dinosaurio.nombre)
    especies_n = func.normalizar_nombre(Dinosaurio.texto_busqueda)
    q_n = func.normalizar_nombre(bindparam("q"))
    puntuacion = (
        func.greatest(
            func.similarity(nombre_n, q_n),
            func.word_similarity(q_n, nombre_n),
            func.word_similarity(q_n, especies_n) * literal(FACTOR_ESPECIE),
        )
        + case((nombre_n.startswith(q_n), literal(BONO_PREFIJO)), else_=literal(0.0))
    ).cast(Float)
    consulta = (
        select(Dinosaurio, puntuacion.label("puntuacion"))
        # Operadores de pg_trgm: usan los índices trigram sobre el nombre y sobre texto_busqueda.
        .where(
            nombre_n.op("%")(q_n)
            | q_n.op("<%")(nombre_n)
            | nombre_n.startswith(q_n)
            | q_n.op("<%")(especies_n)
        )
        .order_by(puntuacion.desc(), Dinosaurio.nombre)
        .limit(MAX_RESULTADOS_BUSQUEDA)
    )
    filas = sesion.execute(consulta, {"q": q}).unique().all()
    return [
        ResultadoBusqueda(**resumen(d), puntuacion=round(min(p, 1.0 + BONO_PREFIJO), 3))
        for d, p in filas
        if p >= UMBRAL_BUSQUEDA
    ]


# --- Catálogos (filtros, cuestionario y mapa) -------------------------------------------------


def grupos(sesion: Session) -> list[GrupoSalida]:
    conteos = dict(
        sesion.execute(
            select(Dinosaurio.grupo, func.count(Dinosaurio.id)).group_by(Dinosaurio.grupo)
        ).all()
    )
    return [
        GrupoSalida(valor=valor, nombre=nombre, silueta=valor, dinosaurios=conteos.get(valor, 0))
        for valor, nombre in NOMBRES_GRUPO.items()
    ]


def periodos(sesion: Session) -> list[PeriodoSalida]:
    filas = sesion.execute(
        select(Periodo, func.count(Dinosaurio.id))
        .outerjoin(Dinosaurio, Dinosaurio.periodo_id == Periodo.id)
        .group_by(Periodo.id)
        .order_by(Periodo.inicio_ma.desc())
    ).all()
    return [
        PeriodoSalida(nombre=p.nombre, inicio_ma=p.inicio_ma, fin_ma=p.fin_ma, dinosaurios=n)
        for p, n in filas
    ]


def dietas(sesion: Session) -> list[DietaSalida]:
    filas = sesion.execute(
        select(Dieta.nombre, func.count(Dinosaurio.id))
        .outerjoin(Dinosaurio, Dinosaurio.dieta_id == Dieta.id)
        .group_by(Dieta.nombre)
        .order_by(Dieta.nombre)
    ).all()
    return [DietaSalida(nombre=nombre, dinosaurios=n) for nombre, n in filas]


def paises(sesion: Session) -> list[PaisSalida]:
    filas = sesion.execute(
        select(
            Pais,
            func.count(distinct(RegistroFosil.dinosaurio_id)),
            func.count(RegistroFosil.id),
        )
        .outerjoin(RegistroFosil, and_(RegistroFosil.pais_id == Pais.id))
        .group_by(Pais.id)
        .order_by(Pais.nombre)
    ).all()
    return [
        PaisSalida(
            iso=p.iso,
            nombre=p.nombre,
            continente=p.continente,
            lat=p.lat,
            lng=p.lng,
            dinosaurios=n_dinos,
            registros=n_reg,
        )
        for p, n_dinos, n_reg in filas
    ]


def creditos(sesion: Session) -> Creditos:
    licencias = sesion.execute(
        select(Imagen.licencia, func.count(Imagen.id))
        .group_by(Imagen.licencia)
        .order_by(func.count(Imagen.id).desc(), Imagen.licencia)
    ).all()
    descripciones = (
        sesion.scalar(select(func.count(Dinosaurio.id)).where(Dinosaurio.descripcion.is_not(None)))
        or 0
    )
    return Creditos(
        fuentes=[
            FuenteCredito(
                nombre="Paleobiology Database",
                url="https://paleobiodb.org",
                licencia="CC BY 4.0",
                uso="Lista de géneros, clasificación, periodo, dieta, autoría y registros fósiles",
            ),
            FuenteCredito(
                nombre="Wikidata",
                url="https://www.wikidata.org",
                licencia="CC0 1.0",
                uso="Identificadores, medidas, imagen principal y países",
            ),
            FuenteCredito(
                nombre="Wikipedia en español",
                url="https://es.wikipedia.org",
                licencia="CC BY-SA 4.0",
                uso="Descripciones (resumen de cada artículo, con enlace)",
            ),
            FuenteCredito(
                nombre="Natural Earth",
                url="https://www.naturalearthdata.com",
                licencia="Dominio público",
                uso="Contornos de los países del mapa (1:110m)",
            ),
            FuenteCredito(
                nombre="Wikimedia Commons",
                url="https://commons.wikimedia.org",
                licencia="La de cada imagen",
                uso="Imágenes, con su autor y licencia",
            ),
        ],
        licencias_imagenes=[LicenciaImagenes(licencia=lic, imagenes=n) for lic, n in licencias],
        descripciones=descripciones,
        nota=(
            "Las siluetas de los dinosaurios sin imagen libre son dibujos originales de Taxodino. "
            "El código de Taxodino es MIT; los datos conservan la licencia de su fuente."
        ),
    )
