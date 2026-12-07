// Búsquedas recientes guardadas en el teléfono (AsyncStorage): no se envían a la API.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { borrarBusquedasRecientes, guardarBusquedaReciente, leerBusquedasRecientes } from '@/lib/almacenLocal';

const CLAVE = ['local', 'busquedas-recientes'] as const;

export function useBusquedasRecientes() {
  const cliente = useQueryClient();
  const recientes = useQuery({ queryKey: CLAVE, queryFn: leerBusquedasRecientes });
  const guardar = useMutation({
    mutationFn: guardarBusquedaReciente,
    onSuccess: (lista) => cliente.setQueryData(CLAVE, lista),
  });
  const borrar = useMutation({
    mutationFn: borrarBusquedasRecientes,
    onSuccess: () => cliente.setQueryData(CLAVE, []),
  });
  return {
    lista: recientes.data ?? [],
    guardar: (nombre: string) => guardar.mutate(nombre),
    borrar: () => borrar.mutate(),
  };
}
