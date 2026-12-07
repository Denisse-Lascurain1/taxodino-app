import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import Login from '@/app/(auth)/login';
import { ErrorApi } from '@/lib/api/errores';

import { envolver } from './utilidades';

const mockIniciarSesion = jest.fn();
const mockReplace = jest.fn();
const mockPush = jest.fn();
let mockParametros: Record<string, string> = {};

jest.mock('expo-router', () => ({
  router: {
    replace: (r: unknown) => mockReplace(r),
    push: (r: unknown) => mockPush(r),
    canGoBack: () => false,
  },
  useLocalSearchParams: () => mockParametros,
}));
jest.mock('@/contexto/Sesion', () => ({
  useSesion: () => ({ iniciarSesion: mockIniciarSesion }),
}));

const pantalla = () => render(envolver(<Login />));
const escribir = async (etiqueta: string, valor: string) =>
  fireEvent.changeText(screen.getByLabelText(etiqueta), valor);
const enviar = () => fireEvent.press(screen.getByRole('button', { name: 'Iniciar sesión' }));

beforeEach(() => {
  jest.clearAllMocks();
  mockParametros = {};
});

describe('Login', () => {
  it('pide los dos campos antes de enviar', async () => {
    await pantalla();
    await enviar();
    expect(screen.getByText('Escribe tu nombre de usuario o correo.')).toBeTruthy();
    expect(screen.getByText('Escribe tu contraseña.')).toBeTruthy();
    expect(mockIniciarSesion).not.toHaveBeenCalled();
  });

  it('inicia sesión con usuario o correo y va a Inicio', async () => {
    mockIniciarSesion.mockResolvedValue(undefined);
    await pantalla();
    await escribir('Usuario o correo', '  ana@ejemplo.com ');
    await escribir('Contraseña', 'dinosaurio123');
    await enviar();
    await waitFor(() => expect(mockReplace).toHaveBeenCalledWith('/(tabs)'));
    expect(mockIniciarSesion).toHaveBeenCalledWith('ana@ejemplo.com', 'dinosaurio123');
  });

  it('muestra «Credenciales inválidas» sin decir cuál campo falló', async () => {
    mockIniciarSesion.mockRejectedValue(new ErrorApi('sesion', 'Credenciales inválidas.', 401));
    await pantalla();
    await escribir('Usuario o correo', 'ana');
    await escribir('Contraseña', 'incorrecta');
    await enviar();
    expect(await screen.findByText('Credenciales inválidas.')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Reintentar' })).toBeNull();
  });

  it('con 429 dice cuánto esperar y no ofrece reintentar', async () => {
    mockIniciarSesion.mockRejectedValue(new ErrorApi('limite', 'Demasiados intentos.', 429, [], 840));
    await pantalla();
    await escribir('Usuario o correo', 'ana');
    await escribir('Contraseña', 'x');
    await enviar();
    expect(await screen.findByText('Por seguridad, espera 14 minutos antes de volver a intentarlo.')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Reintentar' })).toBeNull();
  });

  it('si el servidor despierta, avisa y «Reintentar» vuelve a enviar', async () => {
    mockIniciarSesion
      .mockRejectedValueOnce(new ErrorApi('despertando', 'dormido'))
      .mockResolvedValueOnce(undefined);
    await pantalla();
    await escribir('Usuario o correo', 'ana');
    await escribir('Contraseña', 'dinosaurio123');
    await enviar();
    expect(await screen.findByText('Despertando el servidor…')).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: 'Reintentar' }));
    await waitFor(() => expect(mockReplace).toHaveBeenCalledWith('/(tabs)'));
    expect(mockIniciarSesion).toHaveBeenCalledTimes(2);
  });

  it('sin conexión ofrece «Reintentar»', async () => {
    mockIniciarSesion.mockRejectedValue(new ErrorApi('sin_conexion', 'No hay conexión a internet.'));
    await pantalla();
    await escribir('Usuario o correo', 'ana');
    await escribir('Contraseña', 'x');
    await enviar();
    expect(await screen.findByText('Sin conexión')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Reintentar' })).toBeTruthy();
  });

  it('el botón «Mostrar» revela la contraseña', async () => {
    await pantalla();
    expect(screen.getByLabelText('Contraseña').props.secureTextEntry).toBe(true);
    await fireEvent.press(screen.getByRole('button', { name: 'Mostrar contraseña' }));
    expect(screen.getByLabelText('Contraseña').props.secureTextEntry).toBe(false);
  });

  it('avisa cuando la contraseña se acaba de cambiar', async () => {
    mockParametros = { aviso: 'contrasena' };
    await pantalla();
    expect(screen.getByText('Tu contraseña se cambió. Inicia sesión con la nueva.')).toBeTruthy();
  });

  it('lleva a recuperar la contraseña', async () => {
    await pantalla();
    await fireEvent.press(screen.getByRole('button', { name: '¿Olvidaste tu contraseña?' }));
    expect(mockPush).toHaveBeenCalledWith('/(auth)/recuperar');
  });
});
