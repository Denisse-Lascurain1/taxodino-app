import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import Bienvenida from '@/app/bienvenida';

const mockReemplazar = jest.fn();
jest.mock('expo-router', () => ({ router: { replace: (r: string) => mockReemplazar(r) } }));
jest.mock('@/lib/almacenLocal', () => ({ marcarBienvenidaVista: jest.fn(async () => undefined) }));
jest.mock('@/lib/api/rutas', () => ({
  api: { dinosaurios: jest.fn(async () => ({ elementos: [], total: 1349, pagina: 1, por_pagina: 1 })) },
}));

function conQuery(hijo: ReactNode) {
  const cliente = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return <QueryClientProvider client={cliente}>{hijo}</QueryClientProvider>;
}

describe('Bienvenida', () => {
  it('muestra el total de dinosaurios que da la API', async () => {
    await render(conQuery(<Bienvenida />));
    expect(await screen.findByText('Descubre 1,349 dinosaurios reales, elegidos para ti.')).toBeTruthy();
  });

  it('ofrece crear cuenta, iniciar sesión y explorar sin cuenta', async () => {
    await render(conQuery(<Bienvenida />));
    await fireEvent.press(screen.getByRole('button', { name: 'Explorar sin cuenta' }));
    expect(mockReemplazar).toHaveBeenCalledWith('/cuestionario');
    await fireEvent.press(screen.getByRole('button', { name: 'Crear cuenta' }));
    expect(mockReemplazar).toHaveBeenCalledWith('/(auth)/registro');
    expect(screen.getByRole('button', { name: 'Iniciar sesión' })).toBeTruthy();
  });

  it('la huella tiene etiqueta y el título es un encabezado', async () => {
    await render(conQuery(<Bienvenida />));
    expect(screen.getByLabelText('Huella de Taxodino')).toBeTruthy();
    expect(screen.getByRole('header', { name: 'Taxodino' })).toBeTruthy();
  });
});
