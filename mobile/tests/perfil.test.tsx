import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import { Alert } from 'react-native';

import Perfil from '@/app/(tabs)/perfil';
import { ErrorApi } from '@/lib/api/errores';

import { envolver } from './utilidades';

const USUARIO = {
  id: 1,
  nombre: 'Ana',
  username: 'ana',
  email: 'ana@ejemplo.com',
  email_verificado: false,
  rol: 'usuario',
  created_at: '2026-11-25T00:00:00Z',
};

let mockEstado = 'usuario';
let mockUsuario: typeof USUARIO | null = USUARIO;
const mockCerrarSesion = jest.fn();
const mockRecargar = jest.fn(async () => undefined);
const mockPush = jest.fn();
const mockApi = { reenviarVerificacion: jest.fn() };

jest.mock('expo-router', () => ({
  router: { push: (r: unknown) => mockPush(r) },
  // Ejecuta el efecto una vez, como al enfocar la pantalla.
  useFocusEffect: (efecto: () => void) => {
    const { useEffect } = jest.requireActual('react');
    useEffect(efecto, [efecto]);
  },
}));
jest.mock('@/contexto/Sesion', () => ({
  useSesion: () => ({
    estado: mockEstado,
    usuario: mockUsuario,
    cerrarSesion: mockCerrarSesion,
    recargarUsuario: mockRecargar,
  }),
}));
jest.mock('@/lib/api/rutas', () => ({
  get api() {
    return mockApi;
  },
}));

beforeEach(() => {
  jest.clearAllMocks();
  mockEstado = 'usuario';
  mockUsuario = USUARIO;
});

describe('Perfil con cuenta', () => {
  it('muestra los datos y actualiza el usuario al entrar', async () => {
    await render(envolver(<Perfil />));
    expect(screen.getByText('Ana')).toBeTruthy();
    expect(screen.getByText('@ana')).toBeTruthy();
    expect(screen.getAllByText('ana@ejemplo.com').length).toBeGreaterThan(0);
    expect(mockRecargar).toHaveBeenCalled();
  });

  it('avisa del correo sin verificar y lo reenvía', async () => {
    mockApi.reenviarVerificacion.mockResolvedValue({ detalle: 'Te enviamos un enlace nuevo.' });
    await render(envolver(<Perfil />));
    expect(screen.getByText('Tu correo no está verificado')).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: 'Reenviar correo' }));
    expect(await screen.findByText(/Te enviamos un enlace nuevo\. Si no lo ves.*spam/)).toBeTruthy();
  });

  it('si se reenvía demasiadas veces, pide esperar', async () => {
    mockApi.reenviarVerificacion.mockRejectedValue(new ErrorApi('limite', 'x', 429, [], 600));
    await render(envolver(<Perfil />));
    await fireEvent.press(screen.getByRole('button', { name: 'Reenviar correo' }));
    expect(await screen.findByText('Por seguridad, espera 10 minutos antes de volver a intentarlo.')).toBeTruthy();
  });

  it('con el correo verificado no muestra el aviso', async () => {
    mockUsuario = { ...USUARIO, email_verificado: true };
    await render(envolver(<Perfil />));
    expect(screen.queryByTestId('aviso-correo')).toBeNull();
  });

  it('lleva a editar datos, la dino encuesta y la contraseña', async () => {
    await render(envolver(<Perfil />));
    await fireEvent.press(screen.getByRole('button', { name: 'Editar nombre y usuario' }));
    expect(screen.getByRole('header', { name: 'Dino encuesta' })).toBeTruthy();
    expect(screen.queryByText('Tus gustos')).toBeNull();
    await fireEvent.press(screen.getByRole('button', { name: 'Editar mi dino encuesta' }));
    await fireEvent.press(screen.getByRole('button', { name: 'Cambiar contraseña' }));
    expect(mockPush.mock.calls.map((c) => c[0])).toEqual([
      '/perfil/editar',
      { pathname: '/cuestionario', params: { desde: 'perfil' } },
      '/perfil/contrasena',
    ]);
  });

  it('«Borrar cuenta» abre su pantalla (allí se explica y se pide la contraseña)', async () => {
    await render(envolver(<Perfil />));
    await fireEvent.press(screen.getByRole('button', { name: 'Borrar cuenta' }));
    expect(mockPush).toHaveBeenCalledWith('/perfil/borrar');
  });

  it('cerrar sesión pide confirmación; «en todos los dispositivos» cierra todas', async () => {
    const alerta = jest.spyOn(Alert, 'alert');
    // Botón «Cerrar sesión» (el segundo) del diálogo número n.
    const confirmar = (n: number) => alerta.mock.calls[n]?.[2]?.[1]?.onPress?.();
    await render(envolver(<Perfil />));

    await fireEvent.press(screen.getByRole('button', { name: 'Cerrar sesión' }));
    expect(mockCerrarSesion).not.toHaveBeenCalled();
    confirmar(0);
    expect(mockCerrarSesion).toHaveBeenLastCalledWith(false);

    await fireEvent.press(screen.getByRole('button', { name: 'Cerrar sesión en todos los dispositivos' }));
    expect(alerta.mock.calls[1]?.[0]).toBe('Cerrar sesión en todos los dispositivos');
    confirmar(1);
    await waitFor(() => expect(mockCerrarSesion).toHaveBeenLastCalledWith(true));
  });
});

describe('Perfil sin cuenta', () => {
  it('invita a crear cuenta y deja editar la dino encuesta del teléfono', async () => {
    mockEstado = 'invitado';
    mockUsuario = null;
    await render(envolver(<Perfil />));
    expect(screen.getByText(/Estás usando Taxodino sin cuenta/)).toBeTruthy();
    expect(screen.getByRole('header', { name: 'Dino encuesta' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Editar mi dino encuesta' })).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Cerrar sesión' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Borrar cuenta' })).toBeNull();
  });
});

describe('Acerca de Taxodino en Perfil', () => {
  it.each([
    ['con cuenta', 'usuario'],
    ['sin cuenta', 'invitado'],
  ])('%s lleva a Créditos y fuentes y al Aviso de privacidad', async (_, estado) => {
    mockEstado = estado;
    mockUsuario = estado === 'usuario' ? USUARIO : null;
    await render(envolver(<Perfil />));
    await fireEvent.press(screen.getByRole('button', { name: 'Créditos y fuentes' }));
    expect(mockPush).toHaveBeenCalledWith('/creditos');
    await fireEvent.press(screen.getByRole('button', { name: 'Aviso de privacidad' }));
    expect(mockPush).toHaveBeenCalledWith('/privacidad');
  });
});

describe('Galería de imágenes en Perfil', () => {
  const dev = (globalThis as { __DEV__?: boolean }).__DEV__;
  afterEach(() => {
    (globalThis as { __DEV__?: boolean }).__DEV__ = dev;
  });

  it('en desarrollo aparece el botón', async () => {
    await render(envolver(<Perfil />));
    expect(screen.getByRole('button', { name: 'Galería de imágenes' })).toBeTruthy();
  });

  it('en el APK (__DEV__ falso) no aparece', async () => {
    (globalThis as { __DEV__?: boolean }).__DEV__ = false;
    await render(envolver(<Perfil />));
    expect(screen.queryByRole('button', { name: 'Galería de imágenes' })).toBeNull();
    expect(screen.queryByText('Desarrollo')).toBeNull();
  });
});
