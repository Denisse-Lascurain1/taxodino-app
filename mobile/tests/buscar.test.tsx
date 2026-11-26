import { act, fireEvent, render, screen } from '@testing-library/react-native';

import Buscar from '@/app/(tabs)/buscar';

import { resumen } from './datos';
import { envolver } from './utilidades';

let mockEstado = 'invitado';
const mockPush = jest.fn();
const mockApi = { buscar: jest.fn(), interaccion: jest.fn(async () => undefined) };

jest.mock('expo-router', () => ({ router: { push: (r: unknown) => mockPush(r) } }));
jest.mock('@/contexto/Sesion', () => ({ useSesion: () => ({ estado: mockEstado }) }));
jest.mock('@/lib/api/rutas', () => ({
  get api() {
    return mockApi;
  },
}));

beforeEach(() => {
  jest.clearAllMocks();
  jest.useFakeTimers();
  mockEstado = 'invitado';
});
afterEach(() => jest.useRealTimers());

const escribir = async (texto: string) => {
  await fireEvent.changeText(screen.getByLabelText('Buscar dinosaurios por nombre o especie'), texto);
  await act(async () => {
    await jest.advanceTimersByTimeAsync(300);
  });
};

describe('Buscar', () => {
  it('con menos de 2 letras solo da la pista', async () => {
    await render(envolver(<Buscar />));
    await escribir('t');
    expect(screen.getByText('Busca un dinosaurio')).toBeTruthy();
    expect(mockApi.buscar).not.toHaveBeenCalled();
  });

  it('espera a que se deje de escribir: una sola búsqueda', async () => {
    mockApi.buscar.mockResolvedValue([{ ...resumen(7, 'Tyrannosaurus'), puntuacion: 1.3 }]);
    await render(envolver(<Buscar />));
    const campo = screen.getByLabelText('Buscar dinosaurios por nombre o especie');
    await fireEvent.changeText(campo, 'ti');
    await fireEvent.changeText(campo, 'tira');
    await fireEvent.changeText(campo, 'tiranosaurus');
    await act(async () => {
      await jest.advanceTimersByTimeAsync(300);
    });
    expect(await screen.findByLabelText(/^Tyrannosaurus/)).toBeTruthy();
    expect(mockApi.buscar).toHaveBeenCalledTimes(1);
    expect(mockApi.buscar).toHaveBeenCalledWith('tiranosaurus');
    expect(screen.getByText('1 resultados')).toBeTruthy();
  });

  it('sin resultados lo dice', async () => {
    mockApi.buscar.mockResolvedValue([]);
    await render(envolver(<Buscar />));
    await escribir('zzzz');
    expect(await screen.findByText('Sin resultados para «zzzz»')).toBeTruthy();
  });

  it('con sesión, abrir un resultado registra la búsqueda', async () => {
    mockEstado = 'usuario';
    mockApi.buscar.mockResolvedValue([{ ...resumen(7, 'Tyrannosaurus'), puntuacion: 0.95 }]);
    await render(envolver(<Buscar />));
    await escribir('rex');
    await fireEvent.press(await screen.findByLabelText(/^Tyrannosaurus/));
    expect(mockApi.interaccion).toHaveBeenCalledWith(7, 'busqueda');
    expect(mockPush).toHaveBeenCalledWith({ pathname: '/dinosaurio/[id]', params: { id: '7' } });
  });

  it('como invitado abre la ficha sin registrar nada', async () => {
    mockApi.buscar.mockResolvedValue([{ ...resumen(7, 'Tyrannosaurus'), puntuacion: 0.95 }]);
    await render(envolver(<Buscar />));
    await escribir('rex');
    await fireEvent.press(await screen.findByLabelText(/^Tyrannosaurus/));
    expect(mockApi.interaccion).not.toHaveBeenCalled();
  });
});
