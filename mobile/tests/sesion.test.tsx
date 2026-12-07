// Sincronización del cuestionario del invitado al iniciar sesión o registrarse.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { ProveedorSesion, useSesion } from '@/contexto/Sesion';

const VACIOS = { dieta: [], periodo: [], grupo: [], region: [] };
const LOCALES = { ...VACIOS, grupo: ['teropodo'], periodo: ['Cretácico Superior'] };
const EN_CUENTA = { ...VACIOS, grupo: ['ave'] };

const mockApi = {
  login: jest.fn(async () => ({ access_token: 'a', refresh_token: 'r', token_type: 'bearer', expira_en: 900 })),
  registro: jest.fn(async () => ({})),
  perfil: jest.fn(async () => ({ id: 1, username: 'ana', email_verificado: false })),
  gustos: jest.fn(),
  guardarGustos: jest.fn(async (g: unknown) => g),
  cerrarSesion: jest.fn(async () => undefined),
  borrarCuenta: jest.fn(async () => undefined),
};
const mockLocales = { valor: null as null | typeof LOCALES, borrar: jest.fn(), borrarRecientes: jest.fn() };

// Getter: jest.mock se eleva antes de declarar mockApi, así que se lee al usarse.
jest.mock('@/lib/api/rutas', () => ({
  get api() {
    return mockApi;
  },
}));
jest.mock('@/lib/api/cliente', () => ({
  cuandoSePierdaLaSesion: jest.fn(),
  iniciarSesionConTokens: jest.fn(async () => undefined),
  olvidarSesion: jest.fn(async () => undefined),
  renovarSesion: jest.fn(async () => false),
}));
jest.mock('@/lib/sesion', () => ({ leerRefresh: jest.fn(async () => null) }));
jest.mock('@/lib/almacenLocal', () => {
  const real = jest.requireActual('@/lib/almacenLocal');
  return {
    hayGustos: real.hayGustos,
    leerGustosLocales: jest.fn(async () => mockLocales.valor),
    borrarGustosLocales: jest.fn(async () => mockLocales.borrar()),
    borrarBusquedasRecientes: jest.fn(async () => mockLocales.borrarRecientes()),
  };
});

function envoltorio({ children }: { children: ReactNode }) {
  // Sin temporizador de limpieza del caché, para que Jest pueda salir (ver utilidades.tsx).
  const cliente = new QueryClient({
    defaultOptions: { queries: { gcTime: Infinity }, mutations: { gcTime: Infinity } },
  });
  return (
    <QueryClientProvider client={cliente}>
      <ProveedorSesion>{children}</ProveedorSesion>
    </QueryClientProvider>
  );
}

async function sesionLista() {
  const hook = await renderHook(() => useSesion(), { wrapper: envoltorio });
  await waitFor(() => expect(hook.result.current.estado).toBe('invitado'));
  return hook;
}

beforeEach(() => {
  jest.clearAllMocks();
  mockLocales.valor = null;
});

describe('Sesión: invitado y sincronización de gustos', () => {
  it('sin token guardado empieza como invitado', async () => {
    const { result } = await sesionLista();
    expect(result.current.usuario).toBeNull();
  });

  it('si la cuenta no tiene gustos, sube los del teléfono y los borra del teléfono', async () => {
    mockLocales.valor = LOCALES;
    mockApi.gustos.mockResolvedValue(VACIOS);
    const { result } = await sesionLista();
    await act(() => result.current.iniciarSesion('ana', 'dinosaurio123'));
    expect(result.current.estado).toBe('usuario');
    expect(mockApi.guardarGustos).toHaveBeenCalledWith(LOCALES);
    expect(mockLocales.borrar).toHaveBeenCalled();
    expect(result.current.conflictoGustos).toBeNull();
  });

  it('si la cuenta ya tiene gustos, no los pisa: pregunta', async () => {
    mockLocales.valor = LOCALES;
    mockApi.gustos.mockResolvedValue(EN_CUENTA);
    const { result } = await sesionLista();
    await act(() => result.current.iniciarSesion('ana', 'dinosaurio123'));
    expect(mockApi.guardarGustos).not.toHaveBeenCalled();
    expect(result.current.conflictoGustos).toEqual(LOCALES);

    await act(() => result.current.resolverConflictoGustos(true));
    expect(mockApi.guardarGustos).toHaveBeenCalledWith(LOCALES);
    expect(mockLocales.borrar).toHaveBeenCalled();
    expect(result.current.conflictoGustos).toBeNull();
  });

  it('«Conservar los de mi cuenta» descarta los del teléfono sin enviarlos', async () => {
    mockLocales.valor = LOCALES;
    mockApi.gustos.mockResolvedValue(EN_CUENTA);
    const { result } = await sesionLista();
    await act(() => result.current.iniciarSesion('ana', 'dinosaurio123'));
    await act(() => result.current.resolverConflictoGustos(false));
    expect(mockApi.guardarGustos).not.toHaveBeenCalled();
    expect(mockLocales.borrar).toHaveBeenCalled();
  });

  it('al registrarse también sincroniza', async () => {
    mockLocales.valor = LOCALES;
    mockApi.gustos.mockResolvedValue(VACIOS);
    const { result } = await sesionLista();
    await act(() =>
      result.current.registrar({ nombre: 'Ana', username: 'ana', email: 'ana@e.com', password: 'dinosaurio123' }),
    );
    expect(mockApi.registro).toHaveBeenCalled();
    expect(mockApi.login).toHaveBeenCalledWith('ana', 'dinosaurio123');
    expect(mockApi.guardarGustos).toHaveBeenCalledWith(LOCALES);
  });

  it('cerrar sesión vuelve a invitado', async () => {
    mockApi.gustos.mockResolvedValue(VACIOS);
    const { result } = await sesionLista();
    await act(() => result.current.iniciarSesion('ana', 'dinosaurio123'));
    await act(() => result.current.cerrarSesion());
    expect(result.current.estado).toBe('invitado');
  });

  it('borrar la cuenta la borra en la API, limpia el teléfono y vuelve a invitado', async () => {
    mockApi.gustos.mockResolvedValue(VACIOS);
    const { result } = await sesionLista();
    await act(() => result.current.iniciarSesion('ana', 'dinosaurio123'));
    await act(() => result.current.borrarCuenta('dinosaurio123'));
    expect(mockApi.borrarCuenta).toHaveBeenCalledWith('dinosaurio123');
    expect(mockLocales.borrar).toHaveBeenCalled();
    expect(mockLocales.borrarRecientes).toHaveBeenCalled();
    expect(result.current.estado).toBe('invitado');
    expect(result.current.usuario).toBeNull();
  });

  it('si la API no borra la cuenta, la sesión y el teléfono quedan igual', async () => {
    mockApi.gustos.mockResolvedValue(VACIOS);
    mockApi.borrarCuenta.mockRejectedValueOnce(new Error('403'));
    const { result } = await sesionLista();
    await act(() => result.current.iniciarSesion('ana', 'dinosaurio123'));
    mockLocales.borrar.mockClear();
    await act(() => expect(result.current.borrarCuenta('otra')).rejects.toThrow());
    expect(mockLocales.borrar).not.toHaveBeenCalled();
    expect(mockLocales.borrarRecientes).not.toHaveBeenCalled();
    expect(result.current.estado).toBe('usuario');
  });
});
