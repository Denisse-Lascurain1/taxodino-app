import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import Recuperar from '@/app/(auth)/recuperar';
import Restablecer from '@/app/(auth)/restablecer';
import { ErrorApi } from '@/lib/api/errores';

import { envolver } from './utilidades';

const mockRecuperar = jest.fn();
const mockRestablecer = jest.fn();
const mockReplace = jest.fn();
const mockPush = jest.fn();
const mockOlvidar = jest.fn(async () => undefined);
let mockParametros: Record<string, string> = { email: 'ana@ejemplo.com' };
let mockEstado = 'invitado';

jest.mock('expo-router', () => ({
  router: {
    replace: (r: unknown) => mockReplace(r),
    push: (r: unknown) => mockPush(r),
    canGoBack: () => true,
    back: jest.fn(),
  },
  useLocalSearchParams: () => mockParametros,
}));
jest.mock('@/lib/api/rutas', () => ({
  api: {
    recuperar: (...a: unknown[]) => mockRecuperar(...a),
    restablecer: (...a: unknown[]) => mockRestablecer(...a),
  },
}));

jest.mock('@/contexto/Sesion', () => ({
  useSesion: () => ({ estado: mockEstado, olvidarSesionLocal: mockOlvidar }),
}));

beforeEach(() => {
  jest.clearAllMocks();
  mockParametros = { email: 'ana@ejemplo.com' };
  mockEstado = 'invitado';
});

describe('Recuperar (paso 1)', () => {
  it('valida el correo y, al enviar, pasa al paso 2 con el correo', async () => {
    mockParametros = {};
    mockRecuperar.mockResolvedValue({ detalle: 'ok' });
    await render(envolver(<Recuperar />));
    await fireEvent.press(screen.getByRole('button', { name: 'Enviar código' }));
    expect(screen.getByText(/Escribe un correo válido/)).toBeTruthy();
    await fireEvent.changeText(screen.getByLabelText('Correo'), ' ana@ejemplo.com ');
    await fireEvent.press(screen.getByRole('button', { name: 'Enviar código' }));
    await waitFor(() =>
      expect(mockPush).toHaveBeenCalledWith({
        pathname: '/(auth)/restablecer',
        params: { email: 'ana@ejemplo.com' },
      }),
    );
  });

  it('desde «Cambiar contraseña» llega con el correo de la cuenta ya escrito', async () => {
    mockParametros = { email: 'aidee@ejemplo.com' };
    mockRecuperar.mockResolvedValue({ detalle: 'ok' });
    await render(envolver(<Recuperar />));
    expect(screen.getByLabelText('Correo').props.value).toBe('aidee@ejemplo.com');
    await fireEvent.press(screen.getByRole('button', { name: 'Enviar código' }));
    await waitFor(() => expect(mockRecuperar).toHaveBeenCalledWith('aidee@ejemplo.com'));
  });

  it('sin conexión ofrece «Reintentar»', async () => {
    mockParametros = {};
    mockRecuperar.mockRejectedValue(new ErrorApi('sin_conexion', 'No hay conexión a internet.'));
    await render(envolver(<Recuperar />));
    await fireEvent.changeText(screen.getByLabelText('Correo'), 'ana@ejemplo.com');
    await fireEvent.press(screen.getByRole('button', { name: 'Enviar código' }));
    expect(await screen.findByText('Sin conexión')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Reintentar' })).toBeTruthy();
  });
});

describe('Restablecer (paso 2)', () => {
  const llenar = async (codigo: string, nueva: string, confirmacion = nueva) => {
    await fireEvent.changeText(screen.getByLabelText('Código'), codigo);
    await fireEvent.changeText(screen.getByLabelText('Contraseña nueva'), nueva);
    await fireEvent.changeText(screen.getByLabelText('Repite la contraseña nueva'), confirmacion);
  };
  const enviar = () => fireEvent.press(screen.getByRole('button', { name: 'Cambiar contraseña' }));

  it('el código solo acepta 6 dígitos', async () => {
    await render(envolver(<Restablecer />));
    await fireEvent.changeText(screen.getByLabelText('Código'), '12a 3456789');
    expect(screen.getByLabelText('Código').props.value).toBe('123456');
    await fireEvent.changeText(screen.getByLabelText('Código'), '123');
    await enviar();
    expect(screen.getByText('El código tiene 6 dígitos.')).toBeTruthy();
    expect(mockRestablecer).not.toHaveBeenCalled();
  });

  it('código incorrecto: el mensaje aparece junto al código', async () => {
    mockRestablecer.mockRejectedValue(new ErrorApi('desconocido', 'Código inválido o vencido.', 400));
    await render(envolver(<Restablecer />));
    await llenar('000000', 'nueva-clave-1');
    await enviar();
    expect(await screen.findByText('Código inválido o vencido.')).toBeTruthy();
  });

  it('con el código correcto vuelve al login avisando del cambio', async () => {
    mockRestablecer.mockResolvedValue(undefined);
    await render(envolver(<Restablecer />));
    await llenar('123456', 'nueva-clave-1');
    await enviar();
    await waitFor(() =>
      expect(mockReplace).toHaveBeenCalledWith({
        pathname: '/(auth)/login',
        params: { aviso: 'contrasena' },
      }),
    );
    expect(mockRestablecer).toHaveBeenCalledWith('ana@ejemplo.com', '123456', 'nueva-clave-1');
    // Como invitado no hay sesión que olvidar.
    expect(mockOlvidar).not.toHaveBeenCalled();
  });

  it('con sesión (desde «Cambiar contraseña»): olvida la sesión del teléfono antes de ir al login', async () => {
    mockEstado = 'usuario';
    mockRestablecer.mockResolvedValue(undefined);
    await render(envolver(<Restablecer />));
    await llenar('123456', 'nueva-clave-1');
    await enviar();
    await waitFor(() =>
      expect(mockReplace).toHaveBeenCalledWith({ pathname: '/(auth)/login', params: { aviso: 'contrasena' } }),
    );
    // La API ya revocó todas las sesiones: el teléfono no debe quedarse con tokens revocados.
    expect(mockOlvidar).toHaveBeenCalledTimes(1);
  });

  it('las contraseñas deben coincidir', async () => {
    await render(envolver(<Restablecer />));
    await llenar('123456', 'nueva-clave-1', 'otra-clave-1');
    await enviar();
    expect(screen.getByText('Las contraseñas no coinciden.')).toBeTruthy();
  });

  it('reenviar el código; con 429 dice cuánto esperar', async () => {
    mockRecuperar
      .mockResolvedValueOnce({ detalle: 'ok' })
      .mockRejectedValueOnce(new ErrorApi('limite', 'Demasiados intentos.', 429, [], 3600));
    await render(envolver(<Restablecer />));
    await fireEvent.press(screen.getByRole('button', { name: 'Enviarme otro código' }));
    expect(await screen.findByText('Te enviamos un código nuevo. El anterior ya no sirve.')).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: 'Enviarme otro código' }));
    expect(await screen.findByText(/espera 60 minutos/)).toBeTruthy();
  });
});
