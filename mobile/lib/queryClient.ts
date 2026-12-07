import { QueryClient } from '@tanstack/react-query';

import { ErrorApi } from './api/errores';

// Solo se reintentan los errores de red o del servidor (no los 4xx: repetirlos no cambia nada).
export function debeReintentar(intentos: number, error: unknown): boolean {
  if (intentos >= 3) return false;
  return (
    error instanceof ErrorApi &&
    (error.tipo === 'despertando' || error.tipo === 'servidor' || error.tipo === 'sin_conexion')
  );
}

// Cliente único de TanStack Query para toda la app.
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: debeReintentar,
      retryDelay: (intento) => Math.min(2000 * 2 ** intento, 10_000),
      staleTime: 60_000,
    },
    mutations: { retry: false },
  },
});
