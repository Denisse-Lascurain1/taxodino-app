// Favoritos de la cuenta, paginados con carga continua. Se invalidan al marcar o quitar un favorito
// en la ficha (useSenal) y desaparecen al cerrar sesión (claves bajo 'privado').
import { useInfiniteQuery } from '@tanstack/react-query';

import { useSesion } from '@/contexto/Sesion';
import { api } from '@/lib/api/rutas';

export const POR_PAGINA_FAVORITOS = 20;

export function useFavoritos() {
  const { estado } = useSesion();
  return useInfiniteQuery({
    queryKey: ['privado', 'favoritos'],
    queryFn: ({ pageParam }) => api.favoritos(pageParam, POR_PAGINA_FAVORITOS),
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
