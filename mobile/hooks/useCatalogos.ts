// Catálogos (grupos, periodos, dietas, países): cambian poco, se guardan en caché una hora.
import { useQuery } from '@tanstack/react-query';

import { api } from '@/lib/api/rutas';

const UNA_HORA = 60 * 60 * 1000;

export const useGrupos = () =>
  useQuery({ queryKey: ['catalogos', 'grupos'], queryFn: api.grupos, staleTime: UNA_HORA });

export const usePeriodos = () =>
  useQuery({ queryKey: ['catalogos', 'periodos'], queryFn: api.periodos, staleTime: UNA_HORA });

export const useDietas = () =>
  useQuery({ queryKey: ['catalogos', 'dietas'], queryFn: api.dietas, staleTime: UNA_HORA });

export const usePaises = () =>
  useQuery({ queryKey: ['catalogos', 'paises'], queryFn: api.paises, staleTime: UNA_HORA });

/** Continentes con hallazgos (para la pregunta de región), en orden alfabético. */
export function useContinentes() {
  return useQuery({
    queryKey: ['catalogos', 'paises'],
    queryFn: api.paises,
    staleTime: UNA_HORA,
    select: (paises) =>
      [...new Set(paises.filter((p) => p.dinosaurios > 0).map((p) => p.continente))]
        .filter((c): c is string => !!c)
        .sort((a, b) => a.localeCompare(b, 'es')),
  });
}

/** Fuentes, licencias y totales para la pantalla Créditos. */
export const useCreditos = () =>
  useQuery({ queryKey: ['creditos'], queryFn: api.creditos, staleTime: UNA_HORA });
