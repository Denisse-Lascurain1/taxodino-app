import { fireEvent, render, screen } from '@testing-library/react-native';

import Cuestionario from '@/app/cuestionario';
import { ErrorApi } from '@/lib/api/errores';

import { DIETAS, GRUPOS, PAISES, PERIODOS } from './datos';
import { envolver } from './utilidades';

const mockReplace = jest.fn();
const mockBack = jest.fn();
const mockPush = jest.fn();
let mockParametros: Record<string, string> = {};
let mockEstado = 'invitado';
let mockUsuario: { nombre: string } | null = null;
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
  router: {
    replace: (r: unknown) => mockReplace(r),
    push: (r: unknown) => mockPush(r),
    back: () => mockBack(),
    canGoBack: () => true,
  },
  useLocalSearchParams: () => mockParametros,
}));
jest.mock('@/contexto/Sesion', () => ({ useSesion: () => ({ estado: mockEstado, usuario: mockUsuario }) }));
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
  mockUsuario = null;
  mockLocales.leer.mockResolvedValue(null);
  mockLocales.guardar.mockResolvedValue(undefined);
});

const marcar = (etiqueta: string) => fireEvent.press(screen.getByRole('checkbox', { name: etiqueta }));
// El título lleva emoji en pantalla; el lector de pantalla (y la prueba) usa la etiqueta sin emoji.
const PRIMERA = '¿Cuál es tu tipo de dino?';

describe('Cuestionario', () => {
  it('pregunta grupo, dieta, periodo y región con las opciones de la API', async () => {
    await render(envolver(<Cuestionario />));
    expect(await screen.findByLabelText(PRIMERA)).toBeTruthy();
    expect(screen.getByRole('checkbox', { name: 'Terópodo' })).toBeTruthy();
    expect(screen.getByRole('checkbox', { name: 'Herbívoro' })).toBeTruthy();
    expect(screen.getByRole('checkbox', { name: 'Cretácico Superior' })).toBeTruthy();
    // Región: continentes con hallazgos (sin repetir ni vacíos).
    expect(screen.getByRole('checkbox', { name: 'Asia' })).toBeTruthy();
    expect(screen.queryByRole('checkbox', { name: 'Antártida' })).toBeNull();
  });

  it('invitado: guarda en el teléfono y va a Inicio', async () => {
    await render(envolver(<Cuestionario />));
    await screen.findByLabelText(PRIMERA);
    await marcar('Terópodo');
    await marcar('Carnívoro');
    await marcar('Asia');
    await fireEvent.press(screen.getByRole('button', { name: '¡Ver mis dinos!' }));
    // Pantalla de éxito: no avanza sola; «¡Vámonos!» lleva a Inicio.
    expect(await screen.findByLabelText('¡Listo! Ya sabemos qué te gusta')).toBeTruthy();
    expect(screen.getByText('¡Listo! Ya sabemos qué te gusta\u00A0🦕')).toBeTruthy();
    expect(mockReplace).not.toHaveBeenCalled();
    await fireEvent.press(screen.getByRole('button', { name: '¡Vámonos!' }));
    expect(mockReplace).toHaveBeenCalledWith('/(tabs)');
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
    await screen.findByLabelText(PRIMERA);
    await fireEvent.press(screen.getByRole('button', { name: 'Saltar' }));
    expect(mockReplace).toHaveBeenCalledWith('/(tabs)');
    expect(mockLocales.guardar).not.toHaveBeenCalled();
  });

  it('como máximo 5 por pregunta: el sexto queda deshabilitado', async () => {
    await render(envolver(<Cuestionario />));
    await screen.findByLabelText(PRIMERA);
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
    await fireEvent.press(screen.getByRole('button', { name: '¡Guardar mis gustos!' }));
    expect(await screen.findByLabelText('¡Listo! Guardamos tus nuevos gustos')).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: 'Volver al perfil' }));
    expect(mockBack).toHaveBeenCalled();
    expect(mockApi.guardarGustos).toHaveBeenCalledWith({
      dieta: [],
      periodo: [],
      grupo: ['ave', 'teropodo'],
      region: [],
    });
  });

  it('con cuenta saluda con el primer nombre, en una línea, y anima con su nombre en la barra', async () => {
    mockEstado = 'usuario';
    mockUsuario = { nombre: 'Aidee Lascurain Hernández' };
    await render(envolver(<Cuestionario />));
    const saludo = await screen.findByLabelText('¡Hola, dino Aidee!');
    expect(screen.getByText('¡Hola, dino Aidee!\u00A0🦖')).toBe(saludo);
    // Un nombre largo no rompe el diseño: hasta 2 líneas y, si aun así no cabe, se corta con «…».
    expect(saludo.props).toMatchObject({ numberOfLines: 2, ellipsizeMode: 'tail' });
    // Ya tenía «Ave primitiva» guardado: 1 de 4.
    expect(screen.getByText('1 de 4: ¡buen comienzo!')).toBeTruthy();
    await marcar('Carnívoro');
    expect(screen.getByText('2 de 4: ¡vas rugiendo!')).toBeTruthy();
    await marcar('Asia');
    expect(screen.getByText('3 de 4: ¡Ya casi, dino Aidee!')).toBeTruthy();
    expect(screen.getByTestId('progreso-cuestionario').props.accessibilityValue).toMatchObject({ now: 3, max: 4 });
    expect(screen.getByText('Elige hasta 5 en cada pregunta. Se guarda en tu cuenta.')).toBeTruthy();
  });

  it('invitado: saludo de futuro paleontólogo y barra sin nombre', async () => {
    await render(envolver(<Cuestionario />));
    expect(await screen.findByLabelText('¡Hola, futuro paleontólogo!')).toBeTruthy();
    const saludo = screen.getByText('¡Hola, futuro paleontólogo!\u00A0🦖');
    expect(saludo.props).toMatchObject({ numberOfLines: 2, ellipsizeMode: 'tail' });
    expect(screen.getByText('Responde esta dino encuesta y te recomendaremos los dinosaurios perfectos para ti.')).toBeTruthy();
    expect(screen.getByText('0 de 4: ¡empecemos a excavar!')).toBeTruthy();
    expect(screen.getByLabelText('¿Qué comían tus dinos favoritos?')).toBeTruthy();
    await marcar('Terópodo');
    await marcar('Carnívoro');
    await marcar('Asia');
    expect(screen.getByText('3 de 4: ¡Ya casi!')).toBeTruthy();
    expect(screen.queryByText(/dino Aidee/)).toBeNull();
    expect(screen.getByText('Elige hasta 5 en cada pregunta. Se guarda en este teléfono.')).toBeTruthy();
  });

  it('invitado: la pantalla de éxito invita a crear cuenta para conservar sus gustos', async () => {
    await render(envolver(<Cuestionario />));
    await screen.findByLabelText(PRIMERA);
    await marcar('Terópodo');
    await fireEvent.press(screen.getByRole('button', { name: '¡Ver mis dinos!' }));
    expect(await screen.findByTestId('invitacion-cuenta')).toBeTruthy();
    // El emoji solo se ve; el lector de pantalla lee el título sin él.
    expect(screen.getByLabelText('¿Quieres conservar tus gustos?')).toBeTruthy();
    expect(screen.getByText(/Tus respuestas están solo en este teléfono/)).toBeTruthy();
    // «¡Vámonos!» sigue disponible: la invitación no es un obstáculo.
    expect(screen.getByRole('button', { name: '¡Vámonos!' })).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: 'Crear cuenta' }));
    expect(mockPush).toHaveBeenCalledWith('/(auth)/registro');
    await fireEvent.press(screen.getByRole('button', { name: 'Ya tengo cuenta' }));
    expect(mockPush).toHaveBeenCalledWith('/(auth)/login');
    // Solo abre las pantallas: no sube nada a la API (eso lo hace la sesión al entrar, ADR-0017).
    expect(mockApi.guardarGustos).not.toHaveBeenCalled();
  });

  it('con cuenta, la pantalla de éxito no invita a crear cuenta', async () => {
    mockEstado = 'usuario';
    mockUsuario = { nombre: 'Aidee' };
    await render(envolver(<Cuestionario />));
    await screen.findByLabelText(PRIMERA);
    await fireEvent.press(screen.getByRole('button', { name: '¡Ver mis dinos!' }));
    expect(await screen.findByLabelText('¡Listo! Ya sabemos qué te gusta')).toBeTruthy();
    expect(screen.queryByTestId('invitacion-cuenta')).toBeNull();
  });

  it('desde Inicio: «¡Ver mis dinos!», éxito de la encuesta y «¡Vámonos!» regresa a Inicio', async () => {
    mockEstado = 'usuario';
    mockUsuario = { nombre: 'Aidee' };
    mockParametros = { desde: 'inicio' };
    await render(envolver(<Cuestionario />));
    await screen.findByLabelText(PRIMERA);
    // Textos de la encuesta, no los de Perfil.
    expect(screen.getByLabelText('¡Hola, dino Aidee!')).toBeTruthy();
    expect(screen.queryByText('Tus gustos')).toBeNull();
    expect(screen.queryByRole('button', { name: '¡Guardar mis gustos!' })).toBeNull();
    await marcar('Terópodo');
    await fireEvent.press(screen.getByRole('button', { name: '¡Ver mis dinos!' }));
    expect(await screen.findByLabelText('¡Listo! Ya sabemos qué te gusta')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Volver al perfil' })).toBeNull();
    await fireEvent.press(screen.getByRole('button', { name: '¡Vámonos!' }));
    // Regresa a Inicio (de donde se abrió), sin reemplazar la pantalla.
    expect(mockBack).toHaveBeenCalled();
    expect(mockReplace).not.toHaveBeenCalled();
  });

  it('desde Inicio, «Saltar» también regresa a Inicio sin guardar', async () => {
    mockParametros = { desde: 'inicio' };
    await render(envolver(<Cuestionario />));
    await screen.findByLabelText(PRIMERA);
    await fireEvent.press(screen.getByRole('button', { name: 'Saltar' }));
    expect(mockBack).toHaveBeenCalled();
    expect(mockReplace).not.toHaveBeenCalled();
    expect(mockLocales.guardar).not.toHaveBeenCalled();
  });

  it('desde Perfil, la pantalla de éxito no invita a crear cuenta', async () => {
    mockParametros = { desde: 'perfil' };
    await render(envolver(<Cuestionario />));
    await screen.findByLabelText(PRIMERA);
    await fireEvent.press(screen.getByRole('button', { name: '¡Guardar mis gustos!' }));
    expect(await screen.findByLabelText('¡Listo! Guardamos tus nuevos gustos')).toBeTruthy();
    expect(screen.queryByTestId('invitacion-cuenta')).toBeNull();
  });

  it('si los catálogos no cargan ofrece «Reintentar»', async () => {
    mockApi.grupos.mockRejectedValueOnce(new ErrorApi('sin_conexion', 'No hay conexión a internet.'));
    await render(envolver(<Cuestionario />));
    expect(await screen.findByText('Sin conexión')).toBeTruthy();
    mockApi.grupos.mockResolvedValueOnce(GRUPOS);
    await fireEvent.press(screen.getByRole('button', { name: 'Reintentar' }));
    expect(await screen.findByLabelText(PRIMERA)).toBeTruthy();
  });
});
