import { act, fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import { Alert } from 'react-native';

import BorrarCuenta from '@/app/perfil/borrar';
import { ErrorApi } from '@/lib/api/errores';

import { envolver } from './utilidades';

let mockEstado = 'usuario';
const mockBorrar = jest.fn();
const mockPush = jest.fn();
const mockReplace = jest.fn();
jest.mock('expo-router', () => ({
  router: {
    back: jest.fn(),
    canGoBack: () => true,
    replace: (r: unknown) => mockReplace(r),
    push: (r: unknown) => mockPush(r),
  },
}));
jest.mock('@/contexto/Sesion', () => ({
  useSesion: () => ({ estado: mockEstado, usuario: { email: 'ana@ejemplo.com' }, borrarCuenta: mockBorrar }),
}));

const alerta = jest.spyOn(Alert, 'alert');
// Botones del último diálogo: [Cancelar, Borrar mi cuenta].
const botonDelDialogo = (i: number) => alerta.mock.calls.at(-1)?.[2]?.[i];
const escribir = (valor: string) => fireEvent.changeText(screen.getByLabelText('Contraseña'), valor);
const pedirBorrado = () => fireEvent.press(screen.getByRole('button', { name: 'Borrar mi cuenta' }));

beforeEach(() => {
  jest.clearAllMocks();
  mockEstado = 'usuario';
});

describe('Borrar cuenta', () => {
  it('explica qué se borra, también del teléfono, y que no se puede deshacer', async () => {
    await render(envolver(<BorrarCuenta />));
    expect(screen.getByText('Esto no se puede deshacer')).toBeTruthy();
    expect(screen.getByText('Tu dino encuesta y tus favoritos.')).toBeTruthy();
    expect(screen.getByText(/de este teléfono tu dino encuesta y tus búsquedas recientes/)).toBeTruthy();
  });

  it('sin contraseña no pregunta ni envía', async () => {
    await render(envolver(<BorrarCuenta />));
    await pedirBorrado();
    expect(screen.getByText('Escribe tu contraseña.')).toBeTruthy();
    expect(alerta).not.toHaveBeenCalled();
    expect(mockBorrar).not.toHaveBeenCalled();
  });

  it('pide confirmación; «Cancelar» no borra nada', async () => {
    await render(envolver(<BorrarCuenta />));
    await escribir('dinosaurio123');
    await pedirBorrado();
    expect(alerta.mock.calls[0]?.[0]).toBe('¿Borrar tu cuenta para siempre?');
    expect(botonDelDialogo(0)?.text).toBe('Cancelar');
    botonDelDialogo(0)?.onPress?.();
    expect(mockBorrar).not.toHaveBeenCalled();
  });

  it('al confirmar borra con la contraseña y muestra que se borró', async () => {
    mockBorrar.mockResolvedValue(undefined);
    await render(envolver(<BorrarCuenta />));
    await escribir('dinosaurio123');
    await pedirBorrado();
    expect(botonDelDialogo(1)?.style).toBe('destructive');
    await act(async () => botonDelDialogo(1)?.onPress?.());
    expect(mockBorrar).toHaveBeenCalledWith('dinosaurio123');
    // Ya como invitado, sigue mostrando la confirmación.
    mockEstado = 'invitado';
    expect(await screen.findByText('Tu cuenta se borró')).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: 'Ir a Inicio' }));
    expect(mockReplace).toHaveBeenCalledWith('/(tabs)');
  });

  it('si la contraseña no es correcta lo dice bajo el campo', async () => {
    mockBorrar.mockRejectedValue(new ErrorApi('prohibido', 'La contraseña no es correcta.', 403));
    await render(envolver(<BorrarCuenta />));
    await escribir('otra');
    await pedirBorrado();
    await act(async () => botonDelDialogo(1)?.onPress?.());
    expect(await screen.findByText('La contraseña no es correcta.')).toBeTruthy();
    expect(screen.queryByText('Tu cuenta se borró')).toBeNull();
  });

  it('con demasiados intentos pide esperar', async () => {
    mockBorrar.mockRejectedValue(new ErrorApi('limite', 'Demasiados intentos.', 429, [], 300));
    await render(envolver(<BorrarCuenta />));
    await escribir('dinosaurio123');
    await pedirBorrado();
    await act(async () => botonDelDialogo(1)?.onPress?.());
    await waitFor(() => expect(screen.getByText('Demasiados intentos')).toBeTruthy());
    expect(screen.getByText(/espera 5 minutos/)).toBeTruthy();
  });

  it('«¿Olvidaste tu contraseña?» lleva a la recuperación con el correo de la cuenta', async () => {
    await render(envolver(<BorrarCuenta />));
    await fireEvent.press(screen.getByRole('button', { name: '¿Olvidaste tu contraseña?' }));
    expect(mockPush).toHaveBeenCalledWith({ pathname: '/(auth)/recuperar', params: { email: 'ana@ejemplo.com' } });
  });

  it('sin sesión pide iniciarla', async () => {
    mockEstado = 'invitado';
    await render(envolver(<BorrarCuenta />));
    expect(screen.getByText('Inicia sesión para borrar tu cuenta.')).toBeTruthy();
    expect(screen.queryByLabelText('Contraseña')).toBeNull();
  });
});
