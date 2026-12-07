// Me gusta, favorito y no me interesa en la ficha: cambian al instante (actualización optimista) y se
// corrigen si la API falla. Mismas reglas de exclusión que el backend.
import { useMutation, useQueryClient } from '@tanstack/react-query';

import { api } from '@/lib/api/rutas';
import type { DinosaurioDetalle, MiEstado } from '@/lib/api/tipos';

export type Senal = 'me_gusta' | 'favorito' | 'no_me_interesa';

const RUTA: Record<Senal, 'me-gusta' | 'favorito' | 'no-me-interesa'> = {
  me_gusta: 'me-gusta',
  favorito: 'favorito',
  no_me_interesa: 'no-me-interesa',
};

/** Estado después de marcar o desmarcar: «no me interesa» excluye a los otros dos y viceversa. */
export function aplicarSenal(estado: MiEstado, senal: Senal, marcar: boolean): MiEstado {
  const nuevo = { ...estado, [senal]: marcar };
  if (marcar && senal === 'no_me_interesa') {
    nuevo.me_gusta = false;
    nuevo.favorito = false;
  }
  if (marcar && senal !== 'no_me_interesa') nuevo.no_me_interesa = false;
  return nuevo;
}

export function useSenal(claveFicha: readonly unknown[], dinosaurioId: number) {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: ({ senal, marcar }: { senal: Senal; marcar: boolean }) =>
      api.senal(RUTA[senal], dinosaurioId, marcar),
    onMutate: async ({ senal, marcar }) => {
      await cliente.cancelQueries({ queryKey: claveFicha });
      const anterior = cliente.getQueryData<DinosaurioDetalle>(claveFicha);
      if (anterior?.mi_estado) {
        cliente.setQueryData<DinosaurioDetalle>(claveFicha, {
          ...anterior,
          mi_estado: aplicarSenal(anterior.mi_estado, senal, marcar),
        });
      }
      return { anterior };
    },
    onError: (_error, _variables, contexto) => {
      if (contexto?.anterior) cliente.setQueryData(claveFicha, contexto.anterior);
    },
    onSettled: async () => {
      await cliente.invalidateQueries({ queryKey: claveFicha });
      await cliente.invalidateQueries({ queryKey: ['privado', 'recomendaciones'] });
      await cliente.invalidateQueries({ queryKey: ['privado', 'favoritos'] });
    },
  });
}
