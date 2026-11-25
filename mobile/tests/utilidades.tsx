// Ayudantes para las pruebas de pantallas: zona segura y TanStack Query como en la app.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { ReactNode } from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';

// Teléfono con barra de estado de 47 pt y barra de gestos de 34 pt.
export const METRICAS = {
  frame: { x: 0, y: 0, width: 390, height: 844 },
  insets: { top: 47, left: 0, right: 0, bottom: 34 },
};

export function envolver(hijo: ReactNode) {
  const cliente = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return (
    <SafeAreaProvider initialMetrics={METRICAS}>
      <QueryClientProvider client={cliente}>{hijo}</QueryClientProvider>
    </SafeAreaProvider>
  );
}
