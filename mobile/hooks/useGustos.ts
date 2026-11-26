// Gustos del cuestionario: en la cuenta (con sesión) o en el teléfono (invitado).
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { useSesion } from '@/contexto/Sesion';
import { api } from '@/lib/api/rutas';
import type { Gustos } from '@/lib/api/tipos';
import { GUSTOS_VACIOS, guardarGustosLocales, leerGustosLocales } from '@/lib/almacenLocal';

export function claveGustos(conCuenta: boolean) {
  return conCuenta ? (['privado', 'gustos'] as const) : (['local', 'gustos'] as const);
}

export function useGustos() {
  const { estado } = useSesion();
  const conCuenta = estado === 'usuario';
  return useQuery({
    queryKey: claveGustos(conCuenta),
    queryFn: async (): Promise<Gustos> =>
      conCuenta ? api.gustos() : ((await leerGustosLocales()) ?? GUSTOS_VACIOS),
    enabled: estado !== 'cargando',
  });
}

export function useGuardarGustos() {
  const { estado } = useSesion();
  const conCuenta = estado === 'usuario';
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: async (gustos: Gustos) => {
      if (conCuenta) return api.guardarGustos(gustos);
      await guardarGustosLocales(gustos);
      return gustos;
    },
    onSuccess: async (gustos) => {
      cliente.setQueryData(claveGustos(conCuenta), gustos);
      await cliente.invalidateQueries({ queryKey: ['privado', 'recomendaciones'] });
      await cliente.invalidateQueries({ queryKey: ['recomendaciones'] });
    },
  });
}
