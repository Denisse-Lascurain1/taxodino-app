import { QueryClient } from '@tanstack/react-query';

// Cliente único de TanStack Query para toda la app.
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // Render (plan gratuito) puede tardar en despertar: reintentamos con paciencia.
      retry: 3,
      staleTime: 60_000,
    },
  },
});
