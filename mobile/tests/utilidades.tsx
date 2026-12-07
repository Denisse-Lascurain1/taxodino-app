// Ayudantes para las pruebas de pantallas: zona segura y TanStack Query como en la app.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { ReactNode } from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';

// Teléfono con barra de estado de 47 pt y barra de gestos de 34 pt.
export const METRICAS = {
  frame: { x: 0, y: 0, width: 390, height: 844 },
  insets: { top: 47, left: 0, right: 0, bottom: 34 },
};

// gcTime: Infinity evita el temporizador de 5 min con el que TanStack limpia el caché al desmontar:
// con un solo archivo de pruebas, Jest se quedaba esperándolo antes de salir.
export const OPCIONES_PRUEBA = {
  queries: { retry: false, gcTime: Infinity },
  mutations: { retry: false, gcTime: Infinity },
} as const;

export function envolver(hijo: ReactNode) {
  const cliente = new QueryClient({ defaultOptions: OPCIONES_PRUEBA });
  return (
    <SafeAreaProvider initialMetrics={METRICAS}>
      <QueryClientProvider client={cliente}>{hijo}</QueryClientProvider>
    </SafeAreaProvider>
  );
}
