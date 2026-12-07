import { Redirect } from 'expo-router';
import { useEffect, useState } from 'react';

import { EstadoCarga } from '@/components/Estados';
import { useSesion } from '@/contexto/Sesion';
import { bienvenidaVista } from '@/lib/almacenLocal';

/** Primera vez: bienvenida. Después (o con sesión): Inicio. */
export default function Entrada() {
  const { estado } = useSesion();
  const [vista, setVista] = useState<boolean | null>(null);

  useEffect(() => {
    void bienvenidaVista().then(setVista);
  }, []);

  if (estado === 'cargando' || vista === null) return <EstadoCarga mensaje="Abriendo Taxodino…" />;
  if (estado === 'usuario' || vista) return <Redirect href="/(tabs)" />;
  return <Redirect href="/bienvenida" />;
}
