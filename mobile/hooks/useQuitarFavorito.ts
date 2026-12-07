// Quitar un favorito desde la lista con «Deshacer»: la tarjeta desaparece al instante y el DELETE se
// envía después de 8 s, o antes si se quita otro o se sale de la pantalla. «Deshacer» cancela el envío:
// no hace falta volver a agregarlo y el favorito conserva su fecha (y su lugar en «Más recientes»).
import { useQueryClient } from '@tanstack/react-query';
import { useCallback, useEffect, useRef, useState } from 'react';
import { AccessibilityInfo, Platform } from 'react-native';

import { api } from '@/lib/api/rutas';
import type { DinosaurioResumen } from '@/lib/api/tipos';

export const ESPERA_DESHACER_MS = 8000;

export type AvisoQuitar = { tipo: 'quitado' | 'error'; dinosaurio: DinosaurioResumen };

// En Android el aviso se anuncia por su región en vivo; iOS necesita el anuncio explícito.
function anunciar(mensaje: string) {
  if (Platform.OS === 'ios') AccessibilityInfo.announceForAccessibility(mensaje);
}

export function useQuitarFavorito() {
  const cliente = useQueryClient();
  const [ocultos, setOcultos] = useState<ReadonlySet<number>>(new Set());
  const [aviso, setAviso] = useState<AvisoQuitar | null>(null);
  const pendiente = useRef<{ dinosaurio: DinosaurioResumen; temporizador: ReturnType<typeof setTimeout> } | null>(
    null,
  );
  const temporizadorAviso = useRef<ReturnType<typeof setTimeout> | null>(null);

  const mostrar = useCallback((id: number, visible: boolean) => {
    setOcultos((anterior) => {
      const nuevo = new Set(anterior);
      if (visible) nuevo.delete(id);
      else nuevo.add(id);
      return nuevo;
    });
  }, []);

  const cambiarAviso = useCallback((nuevo: AvisoQuitar | null) => {
    if (temporizadorAviso.current) clearTimeout(temporizadorAviso.current);
    temporizadorAviso.current = null;
    setAviso(nuevo);
    // El aviso de error se va solo; el de «Quitaste…» se va al confirmar o deshacer.
    if (nuevo?.tipo === 'error') {
      temporizadorAviso.current = setTimeout(() => setAviso(null), ESPERA_DESHACER_MS);
    }
  }, []);

  const enviar = useCallback(
    async (d: DinosaurioResumen) => {
      try {
        await api.senal('favorito', d.id, false);
        // La tarjeta sigue oculta hasta que la lista recargada ya no la trae.
        await Promise.all([
          cliente.invalidateQueries({ queryKey: ['privado', 'favoritos'] }),
          cliente.invalidateQueries({ queryKey: ['privado', 'recomendaciones'] }),
          cliente.invalidateQueries({ queryKey: ['dinosaurio', d.id] }),
        ]);
        mostrar(d.id, true);
      } catch {
        mostrar(d.id, true);
        cambiarAviso({ tipo: 'error', dinosaurio: d });
        anunciar(`No pudimos quitar ${d.nombre} de favoritos.`);
      }
    },
    [cliente, mostrar, cambiarAviso],
  );

  /** Envía ya el favorito pendiente (al quitar otro o al salir de la pantalla). */
  const confirmar = useCallback(() => {
    const actual = pendiente.current;
    if (!actual) return;
    clearTimeout(actual.temporizador);
    pendiente.current = null;
    setAviso((a) => (a?.tipo === 'quitado' && a.dinosaurio.id === actual.dinosaurio.id ? null : a));
    void enviar(actual.dinosaurio);
  }, [enviar]);

  const quitar = useCallback(
    (d: DinosaurioResumen) => {
      confirmar();
      mostrar(d.id, false);
      pendiente.current = { dinosaurio: d, temporizador: setTimeout(confirmar, ESPERA_DESHACER_MS) };
      cambiarAviso({ tipo: 'quitado', dinosaurio: d });
      anunciar(`Quitaste ${d.nombre} de favoritos. Puedes deshacerlo.`);
    },
    [confirmar, mostrar, cambiarAviso],
  );

  const deshacer = useCallback(() => {
    const actual = pendiente.current;
    if (!actual) return;
    clearTimeout(actual.temporizador);
    pendiente.current = null;
    mostrar(actual.dinosaurio.id, true);
    cambiarAviso(null);
    anunciar(`${actual.dinosaurio.nombre} sigue en tus favoritos.`);
  }, [mostrar, cambiarAviso]);

  // Si la pantalla se desmonta con uno pendiente, se envía (no se pierde lo que la persona quitó).
  useEffect(
    () => () => {
      confirmar();
      if (temporizadorAviso.current) clearTimeout(temporizadorAviso.current);
    },
    [confirmar],
  );

  return { ocultos, aviso, quitar, deshacer, confirmar };
}
