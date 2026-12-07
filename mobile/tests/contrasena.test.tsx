import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import CambiarContrasena from '@/app/perfil/contrasena';
import { ErrorApi } from '@/lib/api/errores';

import { envolver } from './utilidades';

const mockCambiar = jest.fn();
const mockPush = jest.fn();
jest.mock('expo-router', () => ({
  router: { back: jest.fn(), canGoBack: () => true, replace: jest.fn(), push: (r: unknown) => mockPush(r) },
}));
jest.mock('@/contexto/Sesion', () => ({
  useSesion: () => ({
    estado: 'usuario',
    usuario: { email: 'aidee@ejemplo.com' },
    cambiarContrasena: mockCambiar,
  }),
}));

const escribir = (etiqueta: string, valor: string) => fireEvent.changeText(screen.getByLabelText(etiqueta), valor);
const enviar = () => fireEvent.press(screen.getByRole('button', { name: 'Cambiar contraseña' }));
const llenar = async (actual: string, nueva: string, confirmacion = nueva) => {
  await escribir('Contraseña actual', actual);
  await escribir('Contraseña nueva', nueva);
  await escribir('Repite la contraseña nueva', confirmacion);
};

beforeEach(() => jest.clearAllMocks());

describe('Cambiar contraseña', () => {
  it('«¿Olvidaste tu contraseña?» lleva a la recuperación con el correo de la cuenta', async () => {
    await render(envolver(<CambiarContrasena />));
    // Sigue pidiendo la contraseña actual.
    expect(screen.getByLabelText('Contraseña actual')).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: '¿Olvidaste tu contraseña?' }));
    expect(mockPush).toHaveBeenCalledWith({
      pathname: '/(auth)/recuperar',
      params: { email: 'aidee@ejemplo.com' },
    });
    expect(mockCambiar).not.toHaveBeenCalled();
  });

  it('la cambia y avisa que se cerraron las demás sesiones', async () => {
    mockCambiar.mockResolvedValue(undefined);
    await render(envolver(<CambiarContrasena />));
    await llenar('dinosaurio123', 'triceratops456');
    await enviar();
    await waitFor(() => expect(mockCambiar).toHaveBeenCalledWith('dinosaurio123', 'triceratops456'));
    expect(await screen.findByText('Contraseña cambiada')).toBeTruthy();
    expect(screen.getByText(/cerramos tu sesión en los demás dispositivos/)).toBeTruthy();
  });

  it('valida antes de enviar', async () => {
    await render(envolver(<CambiarContrasena />));
    await llenar('', 'corta', 'otra');
    await enviar();
    expect(screen.getByText('Escribe tu contraseña actual.')).toBeTruthy();
    expect(screen.getByText('La contraseña debe tener de 8 a 64 caracteres.')).toBeTruthy();
    expect(screen.getByText('Las contraseñas no coinciden.')).toBeTruthy();
    expect(mockCambiar).not.toHaveBeenCalled();
  });

  it('la nueva debe ser distinta de la actual', async () => {
    await render(envolver(<CambiarContrasena />));
    await llenar('dinosaurio123', 'dinosaurio123');
    await enviar();
    expect(screen.getByText('La nueva contraseña debe ser distinta de la actual.')).toBeTruthy();
  });

  it('si la actual no es correcta, lo muestra debajo de ese campo', async () => {
    mockCambiar.mockRejectedValue(new ErrorApi('prohibido', 'La contraseña actual no es correcta.', 403));
    await render(envolver(<CambiarContrasena />));
    await llenar('equivocada1', 'triceratops456');
    await enviar();
    expect(await screen.findByText('La contraseña actual no es correcta.')).toBeTruthy();
    expect(screen.queryByText('Contraseña cambiada')).toBeNull();
  });
});
