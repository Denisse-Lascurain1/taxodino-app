import { fireEvent, render, screen } from '@testing-library/react-native';

import Galeria from '@/app/galeria';
import { ErrorApi } from '@/lib/api/errores';

import { resumen } from './datos';
import { envolver } from './utilidades';

const mockApi = { dinosaurios: jest.fn() };
const mockRedirect = jest.fn();
jest.mock('expo-router', () => ({
  router: { push: jest.fn(), back: jest.fn(), canGoBack: () => true },
  Redirect: ({ href }: { href: string }) => {
    mockRedirect(href);
    return null;
  },
}));
jest.mock('@/lib/api/rutas', () => ({
  get api() {
    return mockApi;
  },
}));

const CON_IMAGEN = { miniatura: 'https://upload.wikimedia.org/x-960.jpg' };
const pagina = (elementos: ReturnType<typeof resumen>[], total = elementos.length) => ({
  elementos,
  total,
  pagina: 1,
  por_pagina: 50,
});

beforeEach(() => {
  jest.clearAllMocks();
  mockApi.dinosaurios.mockResolvedValue(
    pagina([
      resumen(1, 'Aardonyx', { ...CON_IMAGEN, imagen_ancho: 2800, imagen_alto: 1000, imagen_tipo: 'ilustracion' }),
      resumen(2, 'Banji', { ...CON_IMAGEN, imagen_ancho: 361, imagen_alto: 481, imagen_tipo: null }),
      resumen(3, 'Coloradisaurus', { imagen_tipo: null }),
    ]),
  );
});

describe('Galería de imágenes (desarrollo)', () => {
  it('en el APK (__DEV__ falso) no se puede abrir: redirige a Inicio sin pedir nada a la API', async () => {
    const dev = (globalThis as { __DEV__?: boolean }).__DEV__;
    (globalThis as { __DEV__?: boolean }).__DEV__ = false;
    try {
      await render(envolver(<Galeria />));
      expect(mockRedirect).toHaveBeenCalledWith('/');
      expect(mockApi.dinosaurios).not.toHaveBeenCalled();
    } finally {
      (globalThis as { __DEV__?: boolean }).__DEV__ = dev;
    }
  });

  it('muestra muchas tarjetas con sus medidas y tipo, en páginas de 50', async () => {
    await render(envolver(<Galeria />));
    expect(await screen.findByText('Aardonyx · 2800×1000 px · horizontal · Ilustración')).toBeTruthy();
    expect(screen.getByText('Banji · 361×481 px · vertical · sin tipo')).toBeTruthy();
    expect(screen.getByText('2 que coinciden · 3 de 3 dinosaurios cargados')).toBeTruthy();
    expect(mockApi.dinosaurios).toHaveBeenCalledWith(1, {}, 50);
  });

  it('filtra por forma y muestra los que usan silueta', async () => {
    await render(envolver(<Galeria />));
    await screen.findByText(/^Aardonyx/);
    await fireEvent.press(screen.getByRole('checkbox', { name: 'Verticales' }));
    expect(screen.queryByText(/^Aardonyx/)).toBeNull();
    expect(screen.getByText(/^Banji/)).toBeTruthy();
    await fireEvent.press(screen.getByRole('checkbox', { name: 'Sin imagen (silueta)' }));
    expect(screen.getByText('Coloradisaurus · silueta')).toBeTruthy();
  });

  it('se puede ver como en la ficha', async () => {
    await render(envolver(<Galeria />));
    await screen.findByText(/^Aardonyx/);
    await fireEvent.press(screen.getByRole('checkbox', { name: 'Como en la ficha' }));
    expect(screen.getAllByTestId('caja-imagen-ficha').length).toBeGreaterThan(0);
  });

  it('si ningún dinosaurio coincide, lo dice y ofrece ver todas', async () => {
    await render(envolver(<Galeria />));
    await screen.findByText(/^Aardonyx/);
    await fireEvent.press(screen.getByRole('checkbox', { name: 'Modelos' }));
    expect(screen.getByText('Ninguna imagen coincide')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Ver todas' })).toBeTruthy();
  });

  it('si la API falla, ofrece «Reintentar»', async () => {
    mockApi.dinosaurios.mockRejectedValue(new ErrorApi('servidor', 'x', 500));
    await render(envolver(<Galeria />));
    expect(await screen.findByRole('button', { name: 'Reintentar' })).toBeTruthy();
  });
});
