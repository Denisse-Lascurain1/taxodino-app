// Cliente HTTP: tokens, renovación única de la sesión y errores de red.
import NetInfo from '@react-native-community/netinfo';

import {
  cuandoSePierdaLaSesion,
  iniciarSesionConTokens,
  olvidarSesion,
  peticion,
} from '@/lib/api/cliente';
import { ErrorApi } from '@/lib/api/errores';

// jest.mock se eleva antes de los import: los mocks aplican igual.
jest.mock('@react-native-community/netinfo', () => ({
  fetch: jest.fn(async () => ({ isConnected: true })),
}));
const mockAlmacen: Record<string, string> = {};
jest.mock('expo-secure-store', () => ({
  getItemAsync: jest.fn(async (k: string) => mockAlmacen[k] ?? null),
  setItemAsync: jest.fn(async (k: string, v: string) => {
    mockAlmacen[k] = v;
  }),
  deleteItemAsync: jest.fn(async (k: string) => {
    delete mockAlmacen[k];
  }),
}));

const json = (status: number, cuerpo: unknown) =>
  new Response(JSON.stringify(cuerpo), { status, headers: { 'Content-Type': 'application/json' } });

const tokens = (n: number) => ({
  access_token: `acceso-${n}`,
  refresh_token: `refresh-${n}`,
  token_type: 'bearer',
  expira_en: 900,
});

let fetchMock: jest.Mock;

beforeEach(async () => {
  fetchMock = jest.fn();
  globalThis.fetch = fetchMock as unknown as typeof fetch;
  await olvidarSesion();
  cuandoSePierdaLaSesion(null);
});

it('agrega el token de acceso y llama a /v1', async () => {
  await iniciarSesionConTokens(tokens(1));
  fetchMock.mockResolvedValueOnce(json(200, { username: 'ana' }));
  await peticion('/perfil', { autenticacion: 'requerida' });
  const [url, init] = fetchMock.mock.calls[0];
  expect(url).toMatch(/\/v1\/perfil$/);
  expect(init.headers.Authorization).toBe('Bearer acceso-1');
});

it('ante 401 renueva UNA sola vez aunque fallen varias peticiones a la vez', async () => {
  await iniciarSesionConTokens(tokens(1));
  let renovaciones = 0;
  fetchMock.mockImplementation(async (url: string, init: RequestInit) => {
    if (url.endsWith('/auth/renovar')) {
      renovaciones += 1;
      await new Promise((r) => setTimeout(r, 10));
      return json(200, tokens(2));
    }
    const auth = (init.headers as Record<string, string>).Authorization;
    return auth === 'Bearer acceso-2' ? json(200, { ok: true }) : json(401, { detalle: 'Sesión no válida o vencida.' });
  });
  const resultados = await Promise.all([
    peticion('/perfil', { autenticacion: 'requerida' }),
    peticion('/favoritos', { autenticacion: 'requerida' }),
    peticion('/perfil/gustos', { autenticacion: 'requerida' }),
  ]);
  expect(resultados).toEqual([{ ok: true }, { ok: true }, { ok: true }]);
  expect(renovaciones).toBe(1);
  expect(mockAlmacen['taxodino.refresh_token']).toBe('refresh-2');
});

it('si la renovación falla, avisa que se perdió la sesión', async () => {
  await iniciarSesionConTokens(tokens(1));
  const perdida = jest.fn();
  cuandoSePierdaLaSesion(perdida);
  fetchMock.mockImplementation(async () => json(401, { detalle: 'Sesión no válida o vencida.' }));
  await expect(peticion('/perfil', { autenticacion: 'requerida' })).rejects.toMatchObject({ tipo: 'sesion' });
  expect(perdida).toHaveBeenCalled();
  expect(mockAlmacen['taxodino.refresh_token']).toBeUndefined();
});

it('con sesión opcional vencida sigue como invitado', async () => {
  await iniciarSesionConTokens(tokens(1));
  fetchMock.mockImplementation(async (url: string, init: RequestInit) => {
    if (url.endsWith('/auth/renovar')) return json(401, { detalle: 'x' });
    const auth = (init.headers as Record<string, string>).Authorization;
    return auth ? json(401, { detalle: 'x' }) : json(200, { id: 1, mi_estado: null });
  });
  await expect(peticion('/dinosaurios/1', { autenticacion: 'opcional' })).resolves.toEqual({ id: 1, mi_estado: null });
});

it('sin red lanza «sin_conexion»; con red pero sin respuesta, «despertando»', async () => {
  fetchMock.mockRejectedValue(new TypeError('Network request failed'));
  (NetInfo.fetch as jest.Mock).mockResolvedValueOnce({ isConnected: false });
  await expect(peticion('/dinosaurios')).rejects.toMatchObject({ tipo: 'sin_conexion' });
  (NetInfo.fetch as jest.Mock).mockResolvedValueOnce({ isConnected: true });
  await expect(peticion('/dinosaurios')).rejects.toMatchObject({ tipo: 'despertando' });
});

it('los errores de la API llegan como ErrorApi con el mensaje del servidor', async () => {
  fetchMock.mockResolvedValueOnce(json(404, { detalle: 'Dinosaurio no encontrado.' }));
  const error = await peticion('/dinosaurios/999').catch((e: unknown) => e);
  expect(error).toBeInstanceOf(ErrorApi);
  expect((error as ErrorApi).message).toBe('Dinosaurio no encontrado.');
});

it('arma la consulta sin valores vacíos', async () => {
  fetchMock.mockResolvedValueOnce(json(200, []));
  await peticion('/dinosaurios', { consulta: { pagina: 1, grupo: 'teropodo', pais: undefined, dieta: '' } });
  expect(fetchMock.mock.calls[0][0]).toMatch(/\/dinosaurios\?pagina=1&grupo=teropodo$/);
});
