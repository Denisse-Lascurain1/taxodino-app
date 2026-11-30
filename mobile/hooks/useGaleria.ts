// Catálogo completo en páginas grandes, para la «Galería de imágenes» (solo en desarrollo).
import { useInfiniteQuery } from '@tanstack/react-query';

import { api } from '@/lib/api/rutas';

export const POR_PAGINA_GALERIA = 50; // el máximo que acepta la API

export function useGaleria() {
  return useInfiniteQuery({
    queryKey: ['galeria'],
    queryFn: ({ pageParam }) => api.dinosaurios(pageParam, {}, POR_PAGINA_GALERIA),
    initialPageParam: 1,
    getNextPageParam: (ultima) =>
      ultima.pagina * ultima.por_pagina < ultima.total ? ultima.pagina + 1 : undefined,
    select: (datos) => ({
      elementos: datos.pages.flatMap((p) => p.elementos),
      total: datos.pages[0]?.total ?? 0,
    }),
  });
}
