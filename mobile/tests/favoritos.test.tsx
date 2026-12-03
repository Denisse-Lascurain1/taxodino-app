import { fireEvent, render, screen } from '@testing-library/react-native';

import Favoritos from '@/app/(tabs)/favoritos';
import { ErrorApi } from '@/lib/api/errores';

import { resumen } from './datos';
import { envolver } from './utilidades';

let mockEstado = 'usuario';
const mockPush = jest.fn();
const mockApi = { favoritos: jest.fn() };

jest.mock('expo-router', () => ({ router: { push: (r: unknown) => mockPush(r) } }));
jest.mock('@/contexto/Sesion', () => ({ useSesion: () => ({ estado: mockEstado }) }));
jest.mock('@/lib/api/rutas', () => ({
  get api() {
    return mockApi;
  },
}));

const pagina = (elementos: ReturnType<typeof resumen>[], total: number, numero = 1) => ({
  elementos,
  total,
  pagina: numero,
  por_pagina: 20,
});

beforeEach(() => {
  jest.clearAllMocks();
  mockEstado = 'usuario';
});

describe('Favoritos', () => {
  it('muestra los favoritos con su total, en páginas de 20', async () => {
    mockApi.favoritos.mockResolvedValue(pagina([resumen(1, 'Velociraptor'), resumen(2, 'Stegosaurus')], 2));
    await render(envolver(<Favoritos />));
    expect(await screen.findByLabelText(/^Velociraptor/)).toBeTruthy();
    expect(screen.getByLabelText(/^Stegosaurus/)).toBeTruthy();
    expect(screen.getByText('2 dinosaurios')).toBeTruthy();
    expect(mockApi.favoritos).toHaveBeenCalledWith(1, 20);
  });

  it('carga la página siguiente al llegar al final', async () => {
    mockApi.favoritos
      .mockResolvedValueOnce(pagina([resumen(1, 'Velociraptor')], 21))
      .mockResolvedValueOnce(pagina([resumen(21, 'Zuniceratops')], 21, 2));
    await render(envolver(<Favoritos />));
    await screen.findByLabelText(/^Velociraptor/);
    await fireEvent(screen.getByTestId('lista-favoritos'), 'onEndReached');
    expect(await screen.findByLabelText(/^Zuniceratops/)).toBeTruthy();
    expect(mockApi.favoritos).toHaveBeenLastCalledWith(2, 20);
  });

  it('sin favoritos explica cómo agregarlos y ofrece explorar', async () => {
    mockApi.favoritos.mockResolvedValue(pagina([], 0));
    await render(envolver(<Favoritos />));
    expect(await screen.findByText('Todavía no tienes favoritos')).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: 'Explorar dinosaurios' }));
    expect(mockPush).toHaveBeenCalledWith('/(tabs)');
  });

  it('si la API falla, ofrece «Reintentar»', async () => {
    mockApi.favoritos.mockRejectedValue(new ErrorApi('sin_conexion', 'No hay conexión a internet.'));
    await render(envolver(<Favoritos />));
    expect(await screen.findByText('Sin conexión')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Reintentar' })).toBeTruthy();
  });

  it('sin cuenta no llama a la API e invita a crear una', async () => {
    mockEstado = 'invitado';
    await render(envolver(<Favoritos />));
    expect(screen.getByText(/Para tener favoritos necesitas una cuenta/)).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: 'Crear cuenta' }));
    expect(mockPush).toHaveBeenCalledWith('/(auth)/registro');
    expect(mockApi.favoritos).not.toHaveBeenCalled();
  });
});
