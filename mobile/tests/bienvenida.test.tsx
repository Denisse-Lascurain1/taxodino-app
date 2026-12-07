import { fireEvent, render, screen } from '@testing-library/react-native';

import Bienvenida from '@/app/bienvenida';

import { envolver } from './utilidades';

const mockReemplazar = jest.fn();
const mockPush = jest.fn();
jest.mock('expo-router', () => ({
  router: { replace: (r: string) => mockReemplazar(r), push: (r: string) => mockPush(r) },
}));
jest.mock('@/lib/almacenLocal', () => ({ marcarBienvenidaVista: jest.fn(async () => undefined) }));
jest.mock('@/lib/api/rutas', () => ({
  api: { dinosaurios: jest.fn(async () => ({ elementos: [], total: 1349, pagina: 1, por_pagina: 1 })) },
}));

describe('Bienvenida', () => {
  it('muestra el total de dinosaurios que da la API', async () => {
    await render(envolver(<Bienvenida />));
    expect(await screen.findByText('Descubre 1,349 dinosaurios reales, elegidos para ti.')).toBeTruthy();
  });

  it('ofrece crear cuenta, iniciar sesión y explorar sin cuenta', async () => {
    await render(envolver(<Bienvenida />));
    await fireEvent.press(screen.getByRole('button', { name: 'Explorar sin cuenta' }));
    expect(mockReemplazar).toHaveBeenCalledWith('/cuestionario');
    await fireEvent.press(screen.getByRole('button', { name: 'Crear cuenta' }));
    expect(mockReemplazar).toHaveBeenCalledWith('/(auth)/registro');
    expect(screen.getByRole('button', { name: 'Iniciar sesión' })).toBeTruthy();
  });

  it('deja leer el aviso de privacidad antes de elegir, sin marcar la bienvenida como vista', async () => {
    const { marcarBienvenidaVista } = jest.requireMock<{ marcarBienvenidaVista: jest.Mock }>('@/lib/almacenLocal');
    marcarBienvenidaVista.mockClear();
    await render(envolver(<Bienvenida />));
    await fireEvent.press(screen.getByRole('button', { name: 'Aviso de privacidad' }));
    expect(mockPush).toHaveBeenCalledWith('/privacidad');
    expect(marcarBienvenidaVista).not.toHaveBeenCalled();
  });

  it('la huella tiene etiqueta y el título es un encabezado', async () => {
    await render(envolver(<Bienvenida />));
    expect(screen.getByLabelText('Huella de Taxodino')).toBeTruthy();
    expect(screen.getByRole('header', { name: 'Taxodino' })).toBeTruthy();
  });

  it('respeta la zona segura (no queda nada bajo la barra de estado)', async () => {
    await render(envolver(<Bienvenida />));
    const estilo = Object.assign(
      {},
      ...[screen.getByTestId('pantalla-bienvenida').props.contentContainerStyle].flat(Infinity).filter(Boolean),
    );
    expect(estilo.paddingTop).toBeGreaterThanOrEqual(47);
  });
});
