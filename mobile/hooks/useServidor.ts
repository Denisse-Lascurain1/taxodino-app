// Comprueba que la API responda antes de cargar datos.
//
// El plan gratuito de Render duerme el servidor tras ~15 min sin uso y tarda hasta un minuto en
// despertar. En lugar de mostrar un error, se muestra "Despertando servidor…" y se reintenta solo
// con espera creciente durante ~90 s. Sin red, se espera a que vuelva la conexión.
import NetInfo from '@react-native-community/netinfo';
import { useCallback, useEffect, useRef, useState } from 'react';

import { ErrorApi } from '@/lib/api/errores';
import { api } from '@/lib/api/rutas';

export type EstadoServidor = 'comprobando' | 'listo' | 'despertando' | 'sin_conexion' | 'fallo';

// Espera antes de cada reintento (segundos). Suman ~90 s.
export const ESPERAS_SEG = [2, 4, 6, 8, 10, 10, 10, 10, 10, 10, 10];

export interface Servidor {
  estado: EstadoServidor;
  intento: number; // reintento actual (1 = el primero tras fallar)
  totalIntentos: number;
  proximoEnSeg: number;
  reintentar: () => void;
}

interface Control {
  activo: boolean;
}

const esperar = (ms: number) => new Promise((r) => setTimeout(r, ms));

// Función fija (no se crea en cada render, para no reiniciar el ciclo).
const comprobarSalud = () => api.salud();

export function useServidor(comprobar: () => Promise<unknown> = comprobarSalud): Servidor {
  const [estado, setEstado] = useState<EstadoServidor>('comprobando');
  const [intento, setIntento] = useState(0);
  const [proximoEnSeg, setProximo] = useState(0);
  const controlActual = useRef<Control | null>(null);

  // Todas las actualizaciones de estado ocurren después de un `await`, nunca al iniciar.
  const ciclo = useCallback(
    async (control: Control) => {
      for (let i = 0; i <= ESPERAS_SEG.length; i++) {
        try {
          await comprobar();
          if (control.activo) setEstado('listo');
          return;
        } catch (error) {
          if (!control.activo) return;
          if (error instanceof ErrorApi && error.tipo === 'sin_conexion') {
            setEstado('sin_conexion'); // se reintenta cuando NetInfo avise que volvió la red
            return;
          }
          const espera = ESPERAS_SEG[i];
          if (espera === undefined) break;
          setEstado('despertando');
          setIntento(i + 1);
          for (let s = espera; s > 0; s--) {
            if (!control.activo) return;
            setProximo(s);
            await esperar(1000);
          }
        }
      }
      if (control.activo) setEstado('fallo');
    },
    [comprobar],
  );

  const arrancar = useCallback(() => {
    if (controlActual.current) controlActual.current.activo = false;
    const control: Control = { activo: true };
    controlActual.current = control;
    void ciclo(control);
    return control;
  }, [ciclo]);

  useEffect(() => {
    // `ciclo` solo actualiza el estado después de un `await` (nunca de forma síncrona), así que
    // no provoca renders en cascada; la regla no puede ver a través de la función asíncrona.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    const control = arrancar();
    return () => {
      control.activo = false; // cancela el ciclo al desmontar
    };
  }, [arrancar]);

  // Reintento automático cuando vuelve la conexión.
  useEffect(() => {
    if (estado !== 'sin_conexion') return;
    return NetInfo.addEventListener((red) => {
      if (red.isConnected) {
        setEstado('comprobando');
        arrancar();
      }
    });
  }, [estado, arrancar]);

  return {
    estado,
    intento,
    totalIntentos: ESPERAS_SEG.length,
    proximoEnSeg,
    reintentar: () => {
      setEstado('comprobando');
      setIntento(0);
      arrancar();
    },
  };
}
