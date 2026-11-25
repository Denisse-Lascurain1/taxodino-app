// Errores de la API convertidos a casos que la interfaz sabe mostrar.

export type TipoError =
  | 'sin_conexion' // el teléfono no tiene red
  | 'despertando' // el servidor gratuito está despertando (tiempo agotado, 502, 503, 504)
  | 'validacion' // 422: errores por campo
  | 'sesion' // 401: sesión vencida o no iniciada
  | 'no_encontrado' // 404
  | 'conflicto' // 409
  | 'limite' // 429: demasiados intentos
  | 'prohibido' // 403
  | 'servidor' // 5xx
  | 'desconocido';

export interface ErrorCampo {
  campo: string;
  mensaje: string;
}

export class ErrorApi extends Error {
  constructor(
    public readonly tipo: TipoError,
    mensaje: string,
    public readonly estado?: number,
    public readonly errores: ErrorCampo[] = [],
    public readonly reintentarEnSeg?: number,
  ) {
    super(mensaje);
    this.name = 'ErrorApi';
  }

  /** Mensaje del primer error de un campo (para mostrarlo debajo de ese campo). */
  errorDe(campo: string): string | undefined {
    return this.errores.find((e) => e.campo === campo)?.mensaje;
  }
}

const POR_ESTADO: Record<number, TipoError> = {
  401: 'sesion',
  403: 'prohibido',
  404: 'no_encontrado',
  409: 'conflicto',
  422: 'validacion',
  429: 'limite',
  502: 'despertando',
  503: 'despertando',
  504: 'despertando',
};

/** Convierte una respuesta HTTP fallida en ErrorApi. La API responde siempre {detalle, errores?}. */
export async function desdeRespuesta(respuesta: Response): Promise<ErrorApi> {
  let cuerpo: { detalle?: string; errores?: ErrorCampo[] } = {};
  try {
    cuerpo = await respuesta.json();
  } catch {
    // El proxy de Render puede responder HTML mientras el servidor despierta.
  }
  const tipo = POR_ESTADO[respuesta.status] ?? (respuesta.status >= 500 ? 'servidor' : 'desconocido');
  const reintentar = Number(respuesta.headers.get('Retry-After')) || undefined;
  return new ErrorApi(
    tipo,
    cuerpo.detalle ?? mensajePorDefecto(tipo),
    respuesta.status,
    cuerpo.errores ?? [],
    reintentar,
  );
}

export function mensajePorDefecto(tipo: TipoError): string {
  switch (tipo) {
    case 'sin_conexion':
      return 'No hay conexión a internet. Revisa tu conexión y vuelve a intentarlo.';
    case 'despertando':
      return 'El servidor está despertando. Puede tardar hasta un minuto.';
    case 'sesion':
      return 'Tu sesión venció. Inicia sesión de nuevo.';
    case 'limite':
      return 'Demasiados intentos. Espera un momento y vuelve a intentarlo.';
    case 'no_encontrado':
      return 'No encontramos lo que buscabas.';
    case 'servidor':
      return 'Algo falló en el servidor. Vuelve a intentarlo en un momento.';
    default:
      return 'Algo salió mal. Vuelve a intentarlo.';
  }
}

/** Mensaje para el usuario a partir de cualquier error (también los que no son ErrorApi). */
export function mensajeDeError(error: unknown): string {
  if (error instanceof ErrorApi) return error.message;
  return mensajePorDefecto('desconocido');
}
