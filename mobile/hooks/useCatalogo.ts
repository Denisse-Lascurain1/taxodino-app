// Catálogo paginado con carga continua: todos los dinosaurios, con filtros opcionales (ADR-0010).
import { useInfiniteQuery } from '@tanstack/react-query';

import { api, type FiltrosCatalogo } from '@/lib/api/rutas';

export const POR_PAGINA = 20;

export function useCatalogo(filtros: FiltrosCatalogo) {
  return useInfiniteQuery({
    queryKey: ['catalogo', filtros],
    queryFn: ({ pageParam }) => api.dinosaurios(pageParam, filtros, POR_PAGINA),
    initialPageParam: 1,
    getNextPageParam: (ultima) =>
      ultima.pagina * ultima.por_pagina < ultima.total ? ultima.pagina + 1 : undefined,
    select: (datos) => ({
      elementos: datos.pages.flatMap((p) => p.elementos),
      total: datos.pages[0]?.total ?? 0,
    }),
  });
}
