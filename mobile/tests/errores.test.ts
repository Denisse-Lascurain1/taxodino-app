import { ErrorApi, desdeRespuesta, mensajeDeError } from '@/lib/api/errores';
import { debeReintentar } from '@/lib/queryClient';

function respuesta(status: number, cuerpo?: unknown, cabeceras: Record<string, string> = {}) {
  return new Response(cuerpo === undefined ? '<html>dormido</html>' : JSON.stringify(cuerpo), {
    status,
    headers: cabeceras,
  });
}

describe('Errores de la API', () => {
  it('422 conserva los errores por campo', async () => {
    const e = await desdeRespuesta(
      respuesta(422, { detalle: 'Datos inválidos.', errores: [{ campo: 'username', mensaje: 'Formato' }] }),
    );
    expect(e.tipo).toBe('validacion');
    expect(e.errorDe('username')).toBe('Formato');
    expect(e.errorDe('email')).toBeUndefined();
  });

  it.each([
    [401, 'sesion'],
    [404, 'no_encontrado'],
    [409, 'conflicto'],
    [502, 'despertando'],
    [503, 'despertando'],
    [500, 'servidor'],
  ])('%i → %s', async (status, tipo) => {
    expect((await desdeRespuesta(respuesta(status, { detalle: 'x' }))).tipo).toBe(tipo);
  });

  it('429 lee Retry-After', async () => {
    const e = await desdeRespuesta(respuesta(429, { detalle: 'Demasiados intentos.' }, { 'Retry-After': '30' }));
    expect(e.tipo).toBe('limite');
    expect(e.reintentarEnSeg).toBe(30);
  });

  it('una respuesta HTML del proxy (servidor despertando) no rompe', async () => {
    const e = await desdeRespuesta(respuesta(503));
    expect(e.tipo).toBe('despertando');
    expect(e.message).toMatch(/despertando/);
  });

  it('los errores desconocidos tienen un mensaje genérico', () => {
    expect(mensajeDeError(new TypeError('detalle interno'))).not.toMatch(/interno/);
  });
});

describe('Reintentos de TanStack Query', () => {
  it('reintenta errores de red y del servidor, no los 4xx', () => {
    expect(debeReintentar(0, new ErrorApi('despertando', ''))).toBe(true);
    expect(debeReintentar(0, new ErrorApi('sin_conexion', ''))).toBe(true);
    expect(debeReintentar(0, new ErrorApi('validacion', ''))).toBe(false);
    expect(debeReintentar(0, new ErrorApi('no_encontrado', ''))).toBe(false);
    expect(debeReintentar(3, new ErrorApi('despertando', ''))).toBe(false);
  });
});
