import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import Cuestionario from '@/app/cuestionario';
import { ErrorApi } from '@/lib/api/errores';

import { DIETAS, GRUPOS, PAISES, PERIODOS } from './datos';
import { envolver } from './utilidades';

const mockReplace = jest.fn();
const mockBack = jest.fn();
let mockParametros: Record<string, string> = {};
let mockEstado = 'invitado';
const mockApi = {
  grupos: jest.fn(async () => GRUPOS),
  dietas: jest.fn(async () => DIETAS),
  periodos: jest.fn(async () => PERIODOS),
  paises: jest.fn(async () => PAISES),
  gustos: jest.fn(async () => ({ dieta: [], periodo: [], grupo: ['ave'], region: [] })),
  guardarGustos: jest.fn(async (g: unknown) => g),
};
const mockLocales = { leer: jest.fn(), guardar: jest.fn() };

jest.mock('expo-router', () => ({
  router: { replace: (r: unknown) => mockReplace(r), back: () => mockBack(), canGoBack: () => true },
  useLocalSearchParams: () => mockParametros,
}));
jest.mock('@/contexto/Sesion', () => ({ useSesion: () => ({ estado: mockEstado }) }));
jest.mock('@/lib/api/rutas', () => ({
  get api() {
    return mockApi;
  },
}));
jest.mock('@/lib/almacenLocal', () => ({
  GUSTOS_VACIOS: { dieta: [], periodo: [], grupo: [], region: [] },
  leerGustosLocales: (...a: unknown[]) => mockLocales.leer(...a),
  guardarGustosLocales: (...a: unknown[]) => mockLocales.guardar(...a),
}));

beforeEach(() => {
  jest.clearAllMocks();
  mockParametros = {};
  mockEstado = 'invitado';
  mockLocales.leer.mockResolvedValue(null);
  mockLocales.guardar.mockResolvedValue(undefined);
});

const marcar = (etiqueta: string) => fireEvent.press(screen.getByRole('checkbox', { name: etiqueta }));

describe('Cuestionario', () => {
  it('pregunta grupo, dieta, periodo y región con las opciones de la API', async () => {
    await render(envolver(<Cuestionario />));
    expect(await screen.findByText('¿Qué tipo de dinosaurios te gustan?')).toBeTruthy();
    expect(screen.getByRole('checkbox', { name: 'Terópodo' })).toBeTruthy();
    expect(screen.getByRole('checkbox', { name: 'Herbívoro' })).toBeTruthy();
    expect(screen.getByRole('checkbox', { name: 'Cretácico Superior' })).toBeTruthy();
    // Región: continentes con hallazgos (sin repetir ni vacíos).
    expect(screen.getByRole('checkbox', { name: 'Asia' })).toBeTruthy();
    expect(screen.queryByRole('checkbox', { name: 'Antártida' })).toBeNull();
  });

  it('invitado: guarda en el teléfono y va a Inicio', async () => {
    await render(envolver(<Cuestionario />));
    await screen.findByText('¿Qué tipo de dinosaurios te gustan?');
    await marcar('Terópodo');
    await marcar('Carnívoro');
    await marcar('Asia');
    await fireEvent.press(screen.getByRole('button', { name: 'Guardar y continuar' }));
    await waitFor(() => expect(mockReplace).toHaveBeenCalledWith('/(tabs)'));
    expect(mockLocales.guardar).toHaveBeenCalledWith({
      grupo: ['teropodo'],
      dieta: ['Carnívoro'],
      periodo: [],
      region: ['Asia'],
    });
    expect(mockApi.guardarGustos).not.toHaveBeenCalled();
  });

  it('«Saltar» va a Inicio sin guardar nada', async () => {
    await render(envolver(<Cuestionario />));
    await screen.findByText('¿Qué tipo de dinosaurios te gustan?');
    await fireEvent.press(screen.getByRole('button', { name: 'Saltar' }));
    expect(mockReplace).toHaveBeenCalledWith('/(tabs)');
    expect(mockLocales.guardar).not.toHaveBeenCalled();
  });

  it('como máximo 5 por pregunta: el sexto queda deshabilitado', async () => {
    await render(envolver(<Cuestionario />));
    await screen.findByText('¿Qué tipo de dinosaurios te gustan?');
    for (const g of GRUPOS.slice(0, 5)) await marcar(g.nombre);
    const sexto = screen.getByRole('checkbox', { name: GRUPOS[5]!.nombre });
    expect(sexto.props.accessibilityState).toMatchObject({ disabled: true, checked: false });
    expect(screen.getByText(/5 de 5 elegidos/)).toBeTruthy();
  });

  it('con cuenta, desde Perfil: parte de lo guardado, guarda en la API y vuelve', async () => {
    mockEstado = 'usuario';
    mockParametros = { desde: 'perfil' };
    await render(envolver(<Cuestionario />));
    expect(await screen.findByText('Tus gustos')).toBeTruthy();
    expect(screen.getByRole('checkbox', { name: 'Ave primitiva' }).props.accessibilityState.checked).toBe(true);
    await marcar('Terópodo');
    await fireEvent.press(screen.getByRole('button', { name: 'Guardar cambios' }));
    await waitFor(() => expect(mockBack).toHaveBeenCalled());
    expect(mockApi.guardarGustos).toHaveBeenCalledWith({
      dieta: [],
      periodo: [],
      grupo: ['ave', 'teropodo'],
      region: [],
    });
  });

  it('si los catálogos no cargan ofrece «Reintentar»', async () => {
    mockApi.grupos.mockRejectedValueOnce(new ErrorApi('sin_conexion', 'No hay conexión a internet.'));
    await render(envolver(<Cuestionario />));
    expect(await screen.findByText('Sin conexión')).toBeTruthy();
    mockApi.grupos.mockResolvedValueOnce(GRUPOS);
    await fireEvent.press(screen.getByRole('button', { name: 'Reintentar' }));
    expect(await screen.findByText('¿Qué tipo de dinosaurios te gustan?')).toBeTruthy();
  });
});
