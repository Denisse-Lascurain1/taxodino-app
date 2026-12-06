import AsyncStorage from '@react-native-async-storage/async-storage';
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react-native';

import Buscar from '@/app/(tabs)/buscar';
import ATAJOS from '@/lib/atajosBusqueda.json';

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

const CLAVE_RECIENTES = 'taxodino.busquedas_recientes';

beforeEach(async () => {
  jest.clearAllMocks();
  await AsyncStorage.clear();
  jest.useFakeTimers();
  mockEstado = 'invitado';
});
afterEach(() => jest.useRealTimers());

const campo = () => screen.getByLabelText('Buscar dinosaurios por nombre o especie');
const escribir = async (texto: string) => {
  await fireEvent.changeText(campo(), texto);
  await act(async () => {
    await jest.advanceTimersByTimeAsync(300);
  });
};
const T_REX = { ...resumen(7, 'Tyrannosaurus'), puntuacion: 0.95 };

describe('Buscar', () => {
  it('con el campo vacío muestra los 12 atajos «Prueba con…» y no busca', async () => {
    await render(envolver(<Buscar />));
    await escribir('t');
    expect(screen.getByText('Busca un dinosaurio')).toBeTruthy();
    expect(screen.getByText('Prueba con…')).toBeTruthy();
    expect(ATAJOS).toHaveLength(12);
    for (const n of ATAJOS) expect(screen.getByRole('button', { name: n })).toBeTruthy();
    // Sin historial todavía, no hay sección de recientes.
    expect(screen.queryByTestId('busquedas-recientes')).toBeNull();
    expect(mockApi.buscar).not.toHaveBeenCalled();
  });

  it('un atajo escribe el nombre y busca de inmediato', async () => {
    mockApi.buscar.mockResolvedValue([T_REX]);
    await render(envolver(<Buscar />));
    await fireEvent.press(screen.getByRole('button', { name: 'Tyrannosaurus' }));
    expect(campo().props.value).toBe('Tyrannosaurus');
    await waitFor(() => expect(mockApi.buscar).toHaveBeenCalledWith('Tyrannosaurus'));
    expect(await screen.findByText('1 resultado')).toBeTruthy();
  });

  it('espera a que se deje de escribir: una sola búsqueda', async () => {
    mockApi.buscar.mockResolvedValue([{ ...T_REX, puntuacion: 1.3 }]);
    await render(envolver(<Buscar />));
    await fireEvent.changeText(campo(), 'ti');
    await fireEvent.changeText(campo(), 'tira');
    await fireEvent.changeText(campo(), 'tiranosaurus');
    await act(async () => {
      await jest.advanceTimersByTimeAsync(300);
    });
    expect(await screen.findByLabelText(/^Tyrannosaurus/)).toBeTruthy();
    expect(mockApi.buscar).toHaveBeenCalledTimes(1);
    expect(mockApi.buscar).toHaveBeenCalledWith('tiranosaurus');
  });

  it('sin resultados: consejos, atajos y «Explorar el catálogo»', async () => {
    mockApi.buscar.mockResolvedValue([]);
    await render(envolver(<Buscar />));
    await escribir('zzzz');
    expect(await screen.findByText('Ningún dinosaurio coincide con «zzzz»')).toBeTruthy();
    expect(screen.getByText(/Prueba solo con la especie, como «rex»/)).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Tyrannosaurus' })).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: 'Explorar el catálogo' }));
    expect(mockPush).toHaveBeenCalledWith('/(tabs)');
  });

  it('abrir un resultado lo guarda en recientes (solo en el teléfono) y se puede volver a buscar', async () => {
    mockApi.buscar.mockResolvedValue([T_REX]);
    await render(envolver(<Buscar />));
    await escribir('rex');
    await fireEvent.press(await screen.findByLabelText(/^Tyrannosaurus/));
    // Al vaciar el campo aparece en «Búsquedas recientes».
    await escribir('');
    const seccion = await screen.findByTestId('busquedas-recientes');
    expect(JSON.parse((await AsyncStorage.getItem(CLAVE_RECIENTES)) ?? '[]')).toEqual(['Tyrannosaurus']);
    expect(within(seccion).getByText('Solo se guardan en este teléfono.')).toBeTruthy();
    expect(within(seccion).getByRole('button', { name: 'Tyrannosaurus' })).toBeTruthy();
  });

  it('las recientes van primero, sin repetir, y «Borrar historial» las quita', async () => {
    await AsyncStorage.setItem(CLAVE_RECIENTES, JSON.stringify(['Spinosaurus', 'Archaeopteryx']));
    await render(envolver(<Buscar />));
    const seccion = await screen.findByTestId('busquedas-recientes');
    const nombres = within(seccion)
      .getAllByRole('button')
      .map((b) => b.props.accessibilityLabel)
      .filter((n) => n !== 'Borrar historial');
    expect(nombres).toEqual(['Spinosaurus', 'Archaeopteryx']);
    await fireEvent.press(screen.getByRole('button', { name: 'Borrar historial' }));
    await waitFor(() => expect(screen.queryByTestId('busquedas-recientes')).toBeNull());
    expect(await AsyncStorage.getItem(CLAVE_RECIENTES)).toBeNull();
  });

  it('con sesión, abrir un resultado registra la búsqueda', async () => {
    mockEstado = 'usuario';
    mockApi.buscar.mockResolvedValue([T_REX]);
    await render(envolver(<Buscar />));
    await escribir('rex');
    await fireEvent.press(await screen.findByLabelText(/^Tyrannosaurus/));
    expect(mockApi.interaccion).toHaveBeenCalledWith(7, 'busqueda');
    expect(mockPush).toHaveBeenCalledWith({ pathname: '/dinosaurio/[id]', params: { id: '7' } });
  });

  it('como invitado abre la ficha sin registrar nada en la API', async () => {
    mockApi.buscar.mockResolvedValue([T_REX]);
    await render(envolver(<Buscar />));
    await escribir('rex');
    await fireEvent.press(await screen.findByLabelText(/^Tyrannosaurus/));
    expect(mockApi.interaccion).not.toHaveBeenCalled();
    expect(mockPush).toHaveBeenCalledWith({ pathname: '/dinosaurio/[id]', params: { id: '7' } });
  });
});
