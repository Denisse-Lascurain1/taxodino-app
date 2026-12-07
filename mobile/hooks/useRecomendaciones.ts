// «Según tus gustos» (ADR-0015): con cuenta usa los gustos guardados en la API; como invitado envía
// los del teléfono. Sin cuestionario, la API responde con dinosaurios de ficha completa.
import { useQuery } from '@tanstack/react-query';

import { useSesion } from '@/contexto/Sesion';
import { api } from '@/lib/api/rutas';

import { useGustos } from './useGustos';

export function useRecomendaciones(limite = 10) {
  const { estado } = useSesion();
  const gustos = useGustos();
  const conCuenta = estado === 'usuario';
  return useQuery({
    queryKey: conCuenta
      ? ['privado', 'recomendaciones', limite]
      : ['recomendaciones', 'invitado', gustos.data, limite],
    queryFn: () =>
      conCuenta ? api.segunMisGustos(limite) : api.segunGustosInvitado(gustos.data ?? {}, limite),
    enabled: estado !== 'cargando' && (conCuenta || gustos.isSuccess),
  });
}
