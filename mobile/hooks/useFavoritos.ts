// Favoritos de la cuenta, paginados con carga continua, con orden y filtro por grupo (los resuelve la
// API). Se invalidan al marcar o quitar un favorito (useSenal, useQuitarFavorito) y desaparecen al
// cerrar sesión (claves bajo 'privado').
import { useInfiniteQuery, useQuery } from '@tanstack/react-query';

import { useSesion } from '@/contexto/Sesion';
import { api, type FiltrosFavoritos } from '@/lib/api/rutas';

export const POR_PAGINA_FAVORITOS = 20;

export type OrdenFavoritos = NonNullable<FiltrosFavoritos['orden']>;

export function useFavoritos(orden: OrdenFavoritos = 'reciente', grupo: string | null = null) {
  const { estado } = useSesion();
  return useInfiniteQuery({
    queryKey: ['privado', 'favoritos', 'lista', orden, grupo ?? 'todos'],
    queryFn: ({ pageParam }) =>
      api.favoritos(pageParam, POR_PAGINA_FAVORITOS, { orden, grupo: grupo ?? undefined }),
    initialPageParam: 1,
    getNextPageParam: (ultima) =>
      ultima.pagina * ultima.por_pagina < ultima.total ? ultima.pagina + 1 : undefined,
    select: (datos) => ({
      elementos: datos.pages.flatMap((p) => p.elementos),
      total: datos.pages[0]?.total ?? 0,
    }),
    enabled: estado === 'usuario',
  });
}

/** Grupos presentes en los favoritos, con cuántos hay de cada uno (chips de filtro). */
export function useGruposFavoritos() {
  const { estado } = useSesion();
  return useQuery({
    queryKey: ['privado', 'favoritos', 'grupos'],
    queryFn: api.gruposFavoritos,
    enabled: estado === 'usuario',
  });
}
