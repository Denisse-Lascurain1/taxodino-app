import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import Registro from '@/app/(auth)/registro';
import { ErrorApi } from '@/lib/api/errores';

import { envolver } from './utilidades';

const mockRegistrar = jest.fn();
const mockReplace = jest.fn();
const mockPush = jest.fn();

jest.mock('expo-router', () => ({
  router: { replace: (r: unknown) => mockReplace(r), push: (r: unknown) => mockPush(r), canGoBack: () => false },
}));
jest.mock('@/contexto/Sesion', () => ({ useSesion: () => ({ registrar: mockRegistrar }) }));

const pantalla = () => render(envolver(<Registro />));

async function llenar(cambios: Record<string, string> = {}) {
  const datos = {
    Nombre: 'Ana',
    'Nombre de usuario': 'Ana.Rex',
    Correo: 'ana@ejemplo.com',
    Contraseña: 'dinosaurio123',
    'Repite la contraseña': 'dinosaurio123',
    ...cambios,
  };
  for (const [etiqueta, valor] of Object.entries(datos)) {
    await fireEvent.changeText(screen.getByLabelText(etiqueta), valor);
  }
}
const enviar = () => fireEvent.press(screen.getByRole('button', { name: 'Crear cuenta' }));

beforeEach(() => jest.clearAllMocks());

describe('Registro', () => {
  it('avisa desde el principio que el correo puede llegar a spam', async () => {
    await pantalla();
    expect(screen.getByText(/revisa la carpeta de spam/)).toBeTruthy();
  });

  it('enlaza al aviso de privacidad antes de crear la cuenta', async () => {
    await pantalla();
    await fireEvent.press(screen.getByRole('button', { name: 'Lee el aviso de privacidad' }));
    expect(mockPush).toHaveBeenCalledWith('/privacidad');
  });

  it('valida antes de enviar con las mismas reglas que la API', async () => {
    await pantalla();
    await llenar({
      'Nombre de usuario': 'ana maria',
      Contraseña: 'corta',
      'Repite la contraseña': 'otra',
    });
    await enviar();
    expect(screen.getByText(/de 3 a 20 caracteres: letras, números/)).toBeTruthy();
    expect(screen.getByText('La contraseña debe tener de 8 a 64 caracteres.')).toBeTruthy();
    expect(screen.getByText('Las contraseñas no coinciden.')).toBeTruthy();
    expect(mockRegistrar).not.toHaveBeenCalled();
  });

  it('envía el usuario en minúsculas y, al terminar, recuerda revisar spam', async () => {
    mockRegistrar.mockResolvedValue(undefined);
    await pantalla();
    await llenar();
    await enviar();
    expect(await screen.findByText(/Tu cuenta está lista/)).toBeTruthy();
    expect(mockRegistrar).toHaveBeenCalledWith({
      nombre: 'Ana',
      username: 'ana.rex',
      email: 'ana@ejemplo.com',
      password: 'dinosaurio123',
    });
    expect(screen.getByText(/revisa la carpeta de spam o correo no deseado/)).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: 'Continuar' }));
    expect(mockReplace).toHaveBeenCalledWith('/(tabs)');
  });

  it('usuario o correo ya en uso (409)', async () => {
    mockRegistrar.mockRejectedValue(
      new ErrorApi('conflicto', 'El nombre de usuario o el correo ya están en uso.', 409),
    );
    await pantalla();
    await llenar();
    await enviar();
    expect(await screen.findByText('El nombre de usuario o el correo ya están en uso.')).toBeTruthy();
  });

  it('muestra junto al campo los errores que devuelve la API (422)', async () => {
    mockRegistrar.mockRejectedValue(
      new ErrorApi('validacion', 'Datos inválidos.', 422, [
        { campo: 'email', mensaje: 'Campo obligatorio.' },
      ]),
    );
    await pantalla();
    await llenar();
    await enviar();
    await waitFor(() => expect(screen.getByText('Campo obligatorio.')).toBeTruthy());
    expect(screen.getByText('Corrige los campos marcados.')).toBeTruthy();
  });
});
