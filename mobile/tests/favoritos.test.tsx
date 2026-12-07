import { act, fireEvent, render, screen } from '@testing-library/react-native';

import Favoritos from '@/app/(tabs)/favoritos';
import { ErrorApi } from '@/lib/api/errores';

import { resumen } from './datos';
import { envolver } from './utilidades';

let mockEstado = 'usuario';
const mockPush = jest.fn();
const mockApi = { favoritos: jest.fn(), gruposFavoritos: jest.fn(), senal: jest.fn() };

jest.mock('expo-router', () => {
  const { useEffect } = jest.requireActual<typeof import('react')>('react');
  return {
    router: { push: (r: unknown) => mockPush(r) },
    // En las pruebas la pantalla «pierde el foco» al desmontarse.
    useFocusEffect: (efecto: () => undefined | (() => void)) => useEffect(efecto, [efecto]),
  };
});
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
const STEGO = resumen(2, 'Stegosaurus', { grupo: 'estegosaurio', grupo_nombre: 'Estegosaurio' });
const DOS = pagina([resumen(1, 'Velociraptor'), STEGO], 2);
const GRUPOS = [
  { valor: 'teropodo', nombre: 'Terópodo', silueta: 'teropodo', favoritos: 1 },
  { valor: 'estegosaurio', nombre: 'Estegosaurio', silueta: 'estegosaurio', favoritos: 1 },
];

const avanzar = async (ms: number) => {
  await act(async () => {
    await jest.advanceTimersByTimeAsync(ms);
  });
};

beforeEach(() => {
  jest.clearAllMocks();
  jest.useFakeTimers();
  mockEstado = 'usuario';
  mockApi.gruposFavoritos.mockResolvedValue(GRUPOS);
  mockApi.senal.mockResolvedValue(undefined);
});
afterEach(() => jest.useRealTimers());

describe('Favoritos', () => {
  it('muestra los favoritos con su total, los más recientes primero, en páginas de 20', async () => {
    mockApi.favoritos.mockResolvedValue(DOS);
    await render(envolver(<Favoritos />));
    expect(await screen.findByLabelText(/^Velociraptor/)).toBeTruthy();
    expect(screen.getByLabelText(/^Stegosaurus/)).toBeTruthy();
    expect(screen.getByText('2 dinosaurios')).toBeTruthy();
    expect(screen.getByRole('checkbox', { name: 'Más recientes', checked: true })).toBeTruthy();
    expect(mockApi.favoritos).toHaveBeenCalledWith(1, 20, { orden: 'reciente', grupo: undefined });
  });

  it('carga la página siguiente al llegar al final', async () => {
    mockApi.favoritos
      .mockResolvedValueOnce(pagina([resumen(1, 'Velociraptor')], 21))
      .mockResolvedValueOnce(pagina([resumen(21, 'Zuniceratops')], 21, 2));
    await render(envolver(<Favoritos />));
    await screen.findByLabelText(/^Velociraptor/);
    await fireEvent(screen.getByTestId('lista-favoritos'), 'onEndReached');
    expect(await screen.findByLabelText(/^Zuniceratops/)).toBeTruthy();
    expect(mockApi.favoritos).toHaveBeenLastCalledWith(2, 20, { orden: 'reciente', grupo: undefined });
  });

  it('«A–Z» pide el orden por nombre a la API', async () => {
    mockApi.favoritos.mockResolvedValue(DOS);
    await render(envolver(<Favoritos />));
    await screen.findByLabelText(/^Velociraptor/);
    await fireEvent.press(screen.getByRole('checkbox', { name: 'A–Z' }));
    await avanzar(0);
    expect(mockApi.favoritos).toHaveBeenLastCalledWith(1, 20, { orden: 'nombre', grupo: undefined });
  });

  it('filtra por un grupo de los que hay en sus favoritos', async () => {
    mockApi.favoritos.mockResolvedValue(DOS);
    await render(envolver(<Favoritos />));
    await screen.findByLabelText(/^Velociraptor/);
    expect(await screen.findByRole('checkbox', { name: 'Todos', checked: true })).toBeTruthy();
    mockApi.favoritos.mockResolvedValue(pagina([STEGO], 1));
    await fireEvent.press(screen.getByRole('checkbox', { name: 'Estegosaurio' }));
    expect(await screen.findByText('1 dinosaurio')).toBeTruthy();
    expect(mockApi.favoritos).toHaveBeenLastCalledWith(1, 20, { orden: 'reciente', grupo: 'estegosaurio' });
    expect(screen.queryByLabelText(/^Velociraptor/)).toBeNull();
  });

  it('con un solo grupo no muestra el filtro por grupo', async () => {
    mockApi.favoritos.mockResolvedValue(DOS);
    mockApi.gruposFavoritos.mockResolvedValue([GRUPOS[0]]);
    await render(envolver(<Favoritos />));
    await screen.findByLabelText(/^Velociraptor/);
    await avanzar(0);
    expect(screen.queryByRole('checkbox', { name: 'Todos' })).toBeNull();
  });

  it('quitar esconde la tarjeta y «Deshacer» la devuelve sin llamar a la API', async () => {
    mockApi.favoritos.mockResolvedValue(DOS);
    await render(envolver(<Favoritos />));
    await screen.findByLabelText(/^Stegosaurus/);
    await fireEvent.press(screen.getByRole('button', { name: 'Quitar Stegosaurus de favoritos' }));
    expect(screen.queryByLabelText(/^Stegosaurus/)).toBeNull();
    expect(screen.getByText('Quitaste Stegosaurus de favoritos')).toBeTruthy();
    expect(screen.getByText('1 dinosaurio')).toBeTruthy();

    await fireEvent.press(screen.getByRole('button', { name: 'Deshacer' }));
    expect(screen.getByLabelText(/^Stegosaurus/)).toBeTruthy();
    expect(screen.queryByTestId('aviso-favoritos')).toBeNull();
    await avanzar(10_000);
    expect(mockApi.senal).not.toHaveBeenCalled();
  });

  it('sin «Deshacer», a los 8 s quita el favorito en la API y recarga la lista', async () => {
    mockApi.favoritos.mockResolvedValueOnce(DOS).mockResolvedValue(pagina([resumen(1, 'Velociraptor')], 1));
    await render(envolver(<Favoritos />));
    await screen.findByLabelText(/^Stegosaurus/);
    await fireEvent.press(screen.getByRole('button', { name: 'Quitar Stegosaurus de favoritos' }));
    await avanzar(7_900);
    expect(mockApi.senal).not.toHaveBeenCalled();
    await avanzar(200);
    expect(mockApi.senal).toHaveBeenCalledWith('favorito', 2, false);
    expect(screen.queryByTestId('aviso-favoritos')).toBeNull();
    expect(screen.queryByLabelText(/^Stegosaurus/)).toBeNull();
    expect(screen.getByText('1 dinosaurio')).toBeTruthy();
  });

  it('al quitar otro, el anterior se envía de inmediato', async () => {
    mockApi.favoritos.mockResolvedValue(DOS);
    await render(envolver(<Favoritos />));
    await screen.findByLabelText(/^Stegosaurus/);
    await fireEvent.press(screen.getByRole('button', { name: 'Quitar Stegosaurus de favoritos' }));
    await fireEvent.press(screen.getByRole('button', { name: 'Quitar Velociraptor de favoritos' }));
    expect(mockApi.senal).toHaveBeenCalledTimes(1);
    expect(mockApi.senal).toHaveBeenCalledWith('favorito', 2, false);
    expect(screen.getByText('Quitaste Velociraptor de favoritos')).toBeTruthy();
  });

  it('al salir de la pantalla envía el que quedó pendiente', async () => {
    mockApi.favoritos.mockResolvedValue(DOS);
    const { unmount } = await render(envolver(<Favoritos />));
    await screen.findByLabelText(/^Stegosaurus/);
    await fireEvent.press(screen.getByRole('button', { name: 'Quitar Stegosaurus de favoritos' }));
    await act(async () => unmount());
    expect(mockApi.senal).toHaveBeenCalledWith('favorito', 2, false);
  });

  it('si la API falla al quitar, la tarjeta vuelve y se avisa', async () => {
    mockApi.favoritos.mockResolvedValue(DOS);
    mockApi.senal.mockRejectedValue(new ErrorApi('sin_conexion', 'No hay conexión a internet.'));
    await render(envolver(<Favoritos />));
    await screen.findByLabelText(/^Stegosaurus/);
    await fireEvent.press(screen.getByRole('button', { name: 'Quitar Stegosaurus de favoritos' }));
    await avanzar(8_000);
    expect(screen.getByLabelText(/^Stegosaurus/)).toBeTruthy();
    expect(screen.getByText(/No pudimos quitar Stegosaurus/)).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Deshacer' })).toBeNull();
  });

  it('sin favoritos muestra la colección vacía con «Explorar dinosaurios» y «Buscar»', async () => {
    mockApi.favoritos.mockResolvedValue(pagina([], 0));
    mockApi.gruposFavoritos.mockResolvedValue([]);
    await render(envolver(<Favoritos />));
    expect(await screen.findByText('Tu colección de dinos está vacía')).toBeTruthy();
    expect(screen.getByText('Toca la estrella en la ficha de un dinosaurio para guardarlo aquí.')).toBeTruthy();
    expect(screen.queryByRole('checkbox', { name: 'A–Z' })).toBeNull();
    await fireEvent.press(screen.getByRole('button', { name: 'Explorar dinosaurios' }));
    expect(mockPush).toHaveBeenCalledWith('/(tabs)');
    await fireEvent.press(screen.getByRole('button', { name: 'Buscar' }));
    expect(mockPush).toHaveBeenCalledWith('/(tabs)/buscar');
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
    expect(mockApi.gruposFavoritos).not.toHaveBeenCalled();
  });
});
