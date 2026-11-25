"""Señales de gusto: favoritos, me gusta, no me interesa y eventos (vista, búsqueda).

Me gusta, favorito y no me interesa son ESTADOS (un registro como máximo por usuario, dinosaurio y
tipo; desmarcar lo borra). "No me interesa" excluye a los otros dos y viceversa. Vista y búsqueda
son EVENTOS y se acumulan. El usuario siempre sale del token.
"""

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import Dinosaurio, Favorito, Interaccion, TipoInteraccion, Usuario
from app.schemas.dinosaurios import DinosaurioResumen, InteraccionEntrada
from app.services import catalogo, recomendaciones

T = TipoInteraccion
# Al marcar un estado se quitan los que lo contradicen.
EXCLUYE = {
    T.ME_GUSTA: (T.NO_ME_INTERESA,),
    T.FAVORITO: (T.NO_ME_INTERESA,),
    T.NO_ME_INTERESA: (T.ME_GUSTA, T.FAVORITO),
}


def _quitar_estado(
    sesion: Session, usuario_id: int, dinosaurio_id: int, tipo: TipoInteraccion
) -> None:
    sesion.execute(
        delete(Interaccion).where(
            Interaccion.usuario_id == usuario_id,
            Interaccion.dinosaurio_id == dinosaurio_id,
            Interaccion.tipo == tipo,
        )
    )
    if tipo == T.FAVORITO:
        sesion.execute(
            delete(Favorito).where(
                Favorito.usuario_id == usuario_id, Favorito.dinosaurio_id == dinosaurio_id
            )
        )


def marcar(sesion: Session, usuario: Usuario, dinosaurio_id: int, tipo: TipoInteraccion) -> None:
    """Idempotente: marcar dos veces deja un solo registro."""
    catalogo.obtener(sesion, dinosaurio_id)  # 404 si no existe
    for contrario in EXCLUYE[tipo]:
        _quitar_estado(sesion, usuario.id, dinosaurio_id, contrario)
    sesion.execute(
        insert(Interaccion)
        .values(usuario_id=usuario.id, dinosaurio_id=dinosaurio_id, tipo=tipo)
        .on_conflict_do_nothing(
            index_elements=["usuario_id", "dinosaurio_id", "tipo"],
            index_where=Interaccion.tipo.in_([T.ME_GUSTA, T.FAVORITO, T.NO_ME_INTERESA]),
        )
    )
    if tipo == T.FAVORITO:
        sesion.execute(
            insert(Favorito)
            .values(usuario_id=usuario.id, dinosaurio_id=dinosaurio_id)
            .on_conflict_do_nothing(index_elements=["usuario_id", "dinosaurio_id"])
        )
    sesion.commit()
    if tipo in (T.ME_GUSTA, T.NO_ME_INTERESA):
        recomendaciones.senal_cambio(usuario.id)


def desmarcar(sesion: Session, usuario: Usuario, dinosaurio_id: int, tipo: TipoInteraccion) -> None:
    """Idempotente: desmarcar algo que no estaba marcado no es un error."""
    catalogo.obtener(sesion, dinosaurio_id)
    _quitar_estado(sesion, usuario.id, dinosaurio_id, tipo)
    sesion.commit()
    if tipo in (T.ME_GUSTA, T.NO_ME_INTERESA):
        recomendaciones.senal_cambio(usuario.id)


def listar_favoritos(
    sesion: Session, usuario: Usuario, pagina: int, por_pagina: int
) -> tuple[list[DinosaurioResumen], int]:
    total = sesion.scalar(
        select(func.count()).select_from(Favorito).where(Favorito.usuario_id == usuario.id)
    )
    dinos = sesion.scalars(
        select(Dinosaurio)
        .join(Favorito, Favorito.dinosaurio_id == Dinosaurio.id)
        .where(Favorito.usuario_id == usuario.id)
        .order_by(Favorito.created_at.desc(), Dinosaurio.nombre)
        .offset((pagina - 1) * por_pagina)
        .limit(por_pagina)
    ).unique()
    return [DinosaurioResumen(**catalogo.resumen(d)) for d in dinos], total or 0


def registrar_evento(sesion: Session, usuario: Usuario, datos: InteraccionEntrada) -> None:
    catalogo.obtener(sesion, datos.dinosaurio_id)
    sesion.add(
        Interaccion(
            usuario_id=usuario.id,
            dinosaurio_id=datos.dinosaurio_id,
            tipo=TipoInteraccion(datos.tipo),
            duracion_seg=datos.duracion_seg,
        )
    )
    sesion.commit()
